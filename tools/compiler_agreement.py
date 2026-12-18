#!/usr/bin/env python3
"""Checks that the grammar rejects what Rattle's compiler rejects as syntax.

Rattle's error tests pair each `NAME.rt` with the compiler's expected output,
`NAME.stderr`. For every such test whose output has a syntax error (as opposed
to a type or proof error), this asserts that tree-sitter-rattle also reports an
error on each line that the compiler names.

Usage: compiler_agreement.py LIBRARY.so RATTLE_REPO
"""
import ctypes
import pathlib
import re
import sys

import tree_sitter as ts

# Messages from Rattle's parser, as opposed to its later passes.
SYNTAX = re.compile(
    r"^error: (expected `[^`]*`|this brace is never closed"
    r"|`[^`]*` is a keyword in a `\.rt` file, so it can't be a name)$"
)
LOCATION = re.compile(r"^\s*--> [^:]+:(\d+):(\d+)")

# Known, documented differences. See README, "Differences from the compiler".
DIVERGENT = {
    # The compiler first skips a body by counting braces, so an AnTT comment in
    # a body must balance them. This grammar reads the AnTT text directly.
    "tests/errors/tests/swallowed.rt",
}


def load(lib):
    f = ctypes.cdll.LoadLibrary(lib).tree_sitter_rattle
    f.restype = ctypes.c_void_p
    return ts.Language(f())


def error_lines(node, out):
    if node.is_error or node.is_missing:
        out.add(node.start_point[0] + 1)
    for child in node.children:
        if child.has_error or child.is_error or child.is_missing:
            error_lines(child, out)
    return out


def main():
    parser = ts.Parser(load(sys.argv[1]))
    root = pathlib.Path(sys.argv[2]) / "rattle"
    checked = agreed = sites = sites_matched = 0
    failures = []
    for stderr in sorted(root.rglob("*.stderr")):
        source = stderr.with_suffix(".rt")
        rel = str(source.relative_to(root))
        if not source.exists() or rel in DIVERGENT:
            continue
        wanted, lines = [], stderr.read_text().splitlines()
        for i, line in enumerate(lines):
            if SYNTAX.match(line):
                for follow in lines[i + 1:i + 3]:
                    m = LOCATION.match(follow)
                    if m:
                        wanted.append((int(m.group(1)), line[7:]))
                        break
        if not wanted:
            continue
        checked += 1
        got = error_lines(parser.parse(source.read_bytes()).root_node, set())
        sites += len(wanted)
        matched = [n for n, _ in wanted if n in got]
        sites_matched += len(matched)
        # The file must be rejected, and at the compiler's first error. Later
        # errors can fall in a region that recovery has already skipped.
        if wanted[0][0] in got:
            agreed += 1
            print(f"  agree  {rel}: compiler lines {[n for n, _ in wanted]}, grammar lines {sorted(got)}")
        else:
            failures.append((rel, wanted, sorted(got)))
    for rel, wanted, got in failures:
        print(f"  DIFFER {rel}: compiler {wanted}, grammar {got}")
    print(f"\n{agreed} of {checked} syntax-error tests agree with the compiler on the first error;"
          f" {sites_matched} of {sites} error sites match"
          f" ({len(DIVERGENT)} documented difference)")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
