#!/usr/bin/env python3
"""Parse every file in a list with the compiled Rattle grammar and report errors.

Usage: corpus_check.py LIBRARY.so PATHS_FILE [--show N] [--json OUT] [--expect FILE --root RATTLE]

With --expect, the check passes when exactly the files listed there fail
(paths relative to Rattle's repository, one per line).

For each file it counts ERROR and MISSING nodes. It prints the share of files
that parse cleanly, then the most common contexts that errors appear in, so
the next grammar change can target the biggest gap first.
"""
import argparse
import collections
import ctypes
import json
import os
import sys

import tree_sitter as ts


def load_language(lib_path):
    lib = ctypes.cdll.LoadLibrary(lib_path)
    fn = lib.tree_sitter_rattle
    fn.restype = ctypes.c_void_p
    return ts.Language(fn())


def first_errors(node, out, limit=3):
    """Collect the outermost ERROR / MISSING nodes, at most `limit`."""
    stack = [node]
    while stack and len(out) < limit:
        n = stack.pop()
        if n.is_error or n.is_missing:
            out.append(n)
            continue
        if n.has_error:
            stack.extend(reversed(n.children))
    return out


def context_of(node, src):
    line_start = src.rfind(b"\n", 0, node.start_byte) + 1
    line_end = src.find(b"\n", node.start_byte)
    if line_end == -1:
        line_end = len(src)
    return src[line_start:line_end].decode("utf-8", "replace").strip()[:140]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("library")
    ap.add_argument("paths")
    ap.add_argument("--show", type=int, default=25)
    ap.add_argument("--json")
    ap.add_argument("--expect")
    ap.add_argument("--root", default=".", help="Rattle's checkout, for the paths in --expect")
    args = ap.parse_args()

    parser = ts.Parser(load_language(args.library))
    paths = [p.strip() for p in open(args.paths) if p.strip()]
    clean, failed = 0, []
    parents = collections.Counter()
    total_bytes = 0
    for path in paths:
        src = open(path, "rb").read()
        total_bytes += len(src)
        tree = parser.parse(src)
        if not tree.root_node.has_error:
            clean += 1
            continue
        errs = first_errors(tree.root_node, [])
        detail = []
        for e in errs:
            kind = "MISSING " + e.type if e.is_missing else "ERROR"
            parent = e.parent.type if e.parent else "-"
            parents[f"{kind} in {parent}"] += 1
            detail.append({"line": e.start_point[0] + 1, "kind": kind,
                           "parent": parent, "text": context_of(e, src)})
        failed.append({"path": path, "errors": detail})

    n = len(paths)
    print(f"files: {n}  clean: {clean}  failing: {len(failed)}  "
          f"clean rate: {100.0 * clean / max(n, 1):.2f}%  bytes: {total_bytes:,}")
    print("\nmost common error contexts:")
    for key, count in parents.most_common(15):
        print(f"  {count:6d}  {key}")
    print(f"\nfirst {args.show} failing files:")
    for f in failed[: args.show]:
        e = f["errors"][0]
        print(f"  {f['path'].split('anthropics/rattle/')[-1]}:{e['line']}  [{e['kind']} in {e['parent']}]  {e['text']}")
    if args.json:
        json.dump({"files": n, "clean": clean, "failed": failed}, open(args.json, "w"), indent=1)
    if args.expect:
        expected = {l.strip() for l in open(args.expect) if l.strip() and not l.startswith("#")}
        got = {os.path.relpath(f["path"], args.root) for f in failed}
        unexpected, missing = sorted(got - expected), sorted(expected - got)
        for g in unexpected:
            print(f"UNEXPECTED failure: {g}")
        for m in missing:
            print(f"expected to fail but parsed: {m}")
        ok = not unexpected and not missing
        print(f"\n{'PASS' if ok else 'FAIL'}: {len(got & expected)} expected failures, {len(unexpected)} unexpected")
        return 0 if ok else 1
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
