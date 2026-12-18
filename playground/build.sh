#!/usr/bin/env bash
# Copies what the playground loads next to index.html. Run after `make wasm`.
set -euo pipefail
cd "$(dirname "$0")"
cp node_modules/web-tree-sitter/web-tree-sitter.js node_modules/web-tree-sitter/web-tree-sitter.wasm .
cp ../out/tree-sitter-rattle.wasm ../out/tree-sitter-antt.wasm .
cp ../queries/highlights.scm rattle-highlights.txt
cp "${ANTT_GRAMMAR:-../../anthropics/rattle/antt/editors/tree-sitter}/queries/highlights.scm" antt-highlights.txt
