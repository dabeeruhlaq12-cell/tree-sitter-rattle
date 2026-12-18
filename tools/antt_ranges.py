#!/usr/bin/env python3
"""Write, for each file, where tree-sitter-rattle finds AnTT text, as JSON lines.

Each record is {"path": .., "ranges": [[start_row, start_col, end_row, end_col], ..], "skip": [..]}
where `skip` holds macros, whose bodies tree-sitter reads only as tokens,
with columns in UTF-16 code units, as VS Code counts them.
Usage: antt_ranges.py LIBRARY.so PATHS_FILE OUT.jsonl
"""
import ctypes, json, sys
import tree_sitter as ts

def load(lib):
    f = ctypes.cdll.LoadLibrary(lib).tree_sitter_rattle
    f.restype = ctypes.c_void_p
    return ts.Language(f())

def utf16_col(line_bytes, byte_col):
    return len(line_bytes[:byte_col].decode("utf-8", "replace").encode("utf-16-le")) // 2

parser = ts.Parser(load(sys.argv[1]))
with open(sys.argv[3], "w") as out:
    for path in (p.strip() for p in open(sys.argv[2]) if p.strip()):
        src = open(path, "rb").read()
        tree = parser.parse(src)
        if tree.root_node.has_error:
            continue
        lines = src.split(b"\n")
        ranges, skip = [], []
        q = [tree.root_node]
        while q:
            n = q.pop()
            if n.type == "antt_text":
                (sr, sc), (er, ec) = n.start_point, n.end_point
                ranges.append([sr, utf16_col(lines[sr], sc), er, utf16_col(lines[er], ec)])
            elif n.type in ("macro_definition", "macro_invocation"):
                # Macro bodies are tokens to tree-sitter; editors may still color
                # the contracts in them as AnTT. Leave them out of the comparison.
                (sr, sc), (er, ec) = n.start_point, n.end_point
                skip.append([sr, utf16_col(lines[sr], sc), er, utf16_col(lines[er], ec)])
            else:
                q.extend(n.children)
        out.write(json.dumps({"path": path, "ranges": ranges, "skip": skip}) + "\n")
