#!/usr/bin/env bash
# Runs every check of this grammar against a checkout of Anthropic's Rattle.
#
#   tools/verify.sh PATH/TO/rattle
#
# 1. tree-sitter's own tests (test/corpus)
# 2. The corpus: every .rt file in Rattle's repository parses, except the
#    syntax-error tests listed in tools/expected_failures.txt
# 3. Consistency: every AnTT block ends where an independent port of
#    AnttText.antt says, and every contract keyword sits where it belongs
# 4. Compiler agreement: the grammar rejects Rattle's syntax-error tests on the
#    lines that the compiler names
# 5. The VS Code grammar's own tests
# 6. The VS Code grammar agrees with tree-sitter on every character of AnTT text
set -euo pipefail
cd "$(dirname "$0")/.."
RATTLE=$(cd "${1:?usage: tools/verify.sh PATH/TO/rattle}" && pwd)
LIST=$(mktemp)
trap 'rm -f "$LIST" "$LIST.jsonl"' EXIT
find "$RATTLE" -name '*.rt' -not -path '*/third_party/*' | sort > "$LIST"

step() { printf '\n== %s\n' "$1"; }

step "tree-sitter tests"
npx tree-sitter generate
npx tree-sitter test

step "corpus: $(wc -l < "$LIST") files"
mkdir -p out
gcc -shared -fPIC -O2 -Isrc src/parser.c src/scanner.c -o out/rattle.so
python3 -W ignore tools/corpus_check.py out/rattle.so "$LIST" --show 10 --expect tools/expected_failures.txt --root "$RATTLE"

step "consistency"
python3 -W ignore tools/consistency_check.py out/rattle.so "$LIST"

step "compiler agreement"
python3 -W ignore tools/compiler_agreement.py out/rattle.so "$RATTLE"

step "VS Code grammar"
(cd editors/vscode && npm test --silent)

step "VS Code grammar against tree-sitter"
python3 -W ignore tools/antt_ranges.py out/rattle.so "$LIST" "$LIST.jsonl"
node editors/vscode/test/differential.js "$LIST.jsonl"

printf '\nAll checks passed.\n'
