#!/usr/bin/env python3
"""Checks that go beyond "the file parsed without errors".

1. Differential test of the AnTT scanner. `antt_len` below is an independent
   Python port of rattle/compiler/syntax/specs/AnttText.antt. For every
   `antt_block` in the corpus, it must end exactly where the C scanner ended it.
2. Keyword placement. Each `requires`, `ensures`, `ghost` and `prove` must sit
   in a node that gives it its Rattle meaning (or in a macro's token tree), and
   none may have been read as a plain name.
3. Clause words. A name spelled like a clause word (`spec`, `total_if`, ...)
   that is directly followed by `{` in a function header would mean a missed
   clause.

Usage: consistency_check.py LIBRARY.so PATHS_FILE
"""
import ctypes
import sys
from collections import Counter

import tree_sitter as ts

# --- An independent port of AnttText.antt ------------------------------------

GAP, WORD, BLOCK, LINE, STRING, ESCAPED = range(6)
DELIMS = set(b" \n(){}.;,@")


def at(text, i):
    return text[i] if 0 <= i < len(text) else 0


def is_plain_byte(b):
    return 0x20 <= b <= 0x7E and b != 0x27 and b != 0x5C


def is_escape(first, second):
    return first == 0x5C and second in b"\\\"'nrt0"


def ends_word(a, b, c):
    return (a in DELIMS or a == 0x22
            or (a == 0xC2 and b in (0xAB, 0xBB))
            or (a == 0xE2 and b == 0xA6 and c in (0x83, 0x84)))


def closes_literal(text, i):
    return at(text, i) == 0x27 and ends_word(at(text, i + 1), at(text, i + 2), at(text, i + 3))


def literal_len(text, start):
    third = at(text, start + 2)
    if at(text, start) != ord("b") or at(text, start + 1) != 0x27:
        return 0
    if is_plain_byte(third) and closes_literal(text, start + 3):
        return 2
    if is_escape(third, at(text, start + 3)) and closes_literal(text, start + 4):
        return 3
    return 0


def step_in_word(a, b, c):
    if a == ord("{") and b == ord("-"):
        return (BLOCK, 0), 1
    if a == 0x22:
        return (STRING, 0), 0
    if a == 0xC2 and b == 0xAB:
        return (ESCAPED, 0), 1
    if a == 0xE2 and b == 0xA6 and c in (0x83, 0x84):
        return (GAP, 0), 2
    if a == ord(".") and b == ord("b") and c == 0x27:
        return (WORD, 0), 0
    if a in DELIMS:
        return (GAP, 0), 0
    return (WORD, 0), 0


def antt_step(mode, a, b, c, literal):
    kind, depth = mode
    if kind == GAP:
        if a == ord("-") and b == ord("-"):
            return (LINE, 0), 0
        if literal:
            return (WORD, 0), literal
        return step_in_word(a, b, c)
    if kind == WORD:
        return step_in_word(a, b, c)
    if kind == BLOCK:
        if a == ord("{") and b == ord("-"):
            return (BLOCK, depth + 1), 1
        if a == ord("-") and b == ord("}"):
            return ((GAP, 0) if depth == 0 else (BLOCK, depth - 1)), 1
        return (BLOCK, depth), 0
    if kind == LINE:
        return ((GAP, 0) if a == 0x0A else (LINE, 0)), 0
    if kind == STRING:
        if a == 0x0A or a == 0x22:
            return (GAP, 0), 0
        return (STRING, 0), (1 if a == 0x5C and b != 0x0A else 0)
    if kind == ESCAPED:
        if a == 0x0A:
            return (GAP, 0), 0
        if a == 0xC2 and b == 0xBB:
            return (GAP, 0), 1
        return (ESCAPED, 0), 0
    raise ValueError(kind)


def antt_len(text):
    """Length of the `{ .. }` at the start of `text`, or None (matched_len)."""
    mode, ignored, depth = (GAP, 0), 0, 1
    i = 1
    while i < len(text):
        byte = text[i]
        if ignored:
            ignored -= 1
            i += 1
            continue
        code = mode[0] in (GAP, WORD)
        opens = code and byte == ord("{") and at(text, i + 1) != ord("-")
        closes = code and byte == ord("}")
        if closes and depth == 1:
            return i + 1
        lit = literal_len(text, i)
        mode, ignored = antt_step(mode, byte, at(text, i + 1), at(text, i + 2), lit)
        depth = depth + 1 if opens else depth - 1 if closes else depth
        i += 1
    return None


# --- Tree checks -------------------------------------------------------------

KEYWORD_HOMES = {
    "requires": {"contract_clause", "token_tree", "token_repetition"},
    "ensures": {"contract_clause", "token_tree", "token_repetition"},
    "ghost": {"contract_clause", "ghost_item", "ghost_use", "field_declaration", "token_tree", "token_repetition"},
    "prove": {"prove_expression", "token_tree", "token_repetition"},
}
CLAUSE_WORDS = {"always", "canceled", "panics_only_if", "spec", "total_if"}


def load(lib):
    f = ctypes.cdll.LoadLibrary(lib).tree_sitter_rattle
    f.restype = ctypes.c_void_p
    return ts.Language(f())


def walk(node):
    cursor = node.walk()
    visited = False
    while True:
        if not visited:
            yield cursor.node
            if cursor.goto_first_child():
                continue
        if cursor.goto_next_sibling():
            visited = False
            continue
        if not cursor.goto_parent():
            return
        visited = True


def main():
    parser = ts.Parser(load(sys.argv[1]))
    paths = [p.strip() for p in open(sys.argv[2]) if p.strip()]
    stats = Counter()
    problems = []
    for path in paths:
        src = open(path, "rb").read()
        tree = parser.parse(src)
        if tree.root_node.has_error:
            stats["skipped (has errors)"] += 1
            continue
        stats["files"] += 1
        for n in walk(tree.root_node):
            t = n.type
            if t == "antt_block":
                stats["antt blocks"] += 1
                expected = antt_len(src[n.start_byte:])
                if expected != n.end_byte - n.start_byte:
                    problems.append((path, n.start_point[0] + 1,
                                     f"antt block ends at {n.end_byte - n.start_byte}, spec says {expected}"))
            elif not n.is_named and t in KEYWORD_HOMES:
                stats[f"'{t}' keywords"] += 1
                parent = n.parent.type if n.parent else "-"
                if parent not in KEYWORD_HOMES[t]:
                    problems.append((path, n.start_point[0] + 1, f"'{t}' inside {parent}"))
            elif t == "identifier":
                text = src[n.start_byte:n.end_byte].decode()
                if text in ("requires", "ensures"):
                    problems.append((path, n.start_point[0] + 1, f"keyword {text} read as a name"))
                elif text in CLAUSE_WORDS:
                    nxt = n.next_sibling
                    in_header = n.parent and n.parent.type in ("function_item", "function_signature_item", "where_clause")
                    if in_header and nxt is not None and nxt.type in ("{", "block"):
                        problems.append((path, n.start_point[0] + 1, f"clause word {text} read as a name"))
            elif t == "contract_clause":
                stats["contract clauses"] += 1
    for k, v in sorted(stats.items()):
        print(f"{k:>24}: {v:,}")
    print(f"{'problems':>24}: {len(problems)}")
    for p in problems[:30]:
        print("   ", *p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
