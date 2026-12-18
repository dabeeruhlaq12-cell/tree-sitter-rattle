#!/usr/bin/env bash
# Regenerate, compile and run the corpus check. Usage: tools/check.sh PATHS_FILE [extra args]
set -euo pipefail
cd "$(dirname "$0")/.."
if ! out=$(npx tree-sitter generate 2>&1); then echo "$out"; exit 2; fi
echo "$out" | grep -v "supertype" || true
mkdir -p out
gcc -shared -fPIC -O1 -Isrc src/parser.c src/scanner.c -o out/rattle.so
python3 -W ignore tools/corpus_check.py out/rattle.so "$@"
