// Checks the TextMate grammar against tree-sitter-rattle on a corpus.
//
// For every non-blank character, VS Code's tokenizer must put it inside
// `meta.embedded.block.antt` exactly when tree-sitter puts it inside an
// `antt_text` node. Usage: node differential.js RANGES.jsonl
const fs = require('fs');
const path = require('path');
const readline = require('readline');
const vsctm = require('vscode-textmate');
const oniguruma = require('vscode-oniguruma');

const syntaxes = path.join(__dirname, '..', 'syntaxes');
const wasm = fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm')).buffer;

async function main() {
  await oniguruma.loadWASM(wasm);
  const registry = new vsctm.Registry({
    onigLib: Promise.resolve({
      createOnigScanner: (p) => new oniguruma.OnigScanner(p),
      createOnigString: (s) => new oniguruma.OnigString(s),
    }),
    loadGrammar: async (scope) => {
      const file = { 'source.rattle': 'rattle.tmLanguage.json', 'source.antt': 'antt.tmLanguage.json' }[scope];
      if (!file) return null;
      const p = path.join(syntaxes, file);
      return vsctm.parseRawGrammar(fs.readFileSync(p, 'utf8'), p);
    },
  });
  const grammar = await registry.loadGrammar('source.rattle');

  let files = 0, chars = 0, bad = 0;
  const failures = [];
  const rl = readline.createInterface({ input: fs.createReadStream(process.argv[2]) });
  for await (const line of rl) {
    const { path: file, ranges, skip = [] } = JSON.parse(line);
    const lines = fs.readFileSync(file, 'utf8').split('\n');
    const within = (list) => (r, c) => list.some(([sr, sc, er, ec]) =>
      (r > sr || (r === sr && c >= sc)) && (r < er || (r === er && c < ec)));
    const inside = within(ranges);
    const skipped = within(skip);
    let state = vsctm.INITIAL;
    let firstMismatch = null;
    for (let r = 0; r < lines.length; r++) {
      const text = lines[r];
      const result = grammar.tokenizeLine(text, state);
      state = result.ruleStack;
      for (const tok of result.tokens) {
        const embedded = tok.scopes.some((s) => s.startsWith('meta.embedded.block.antt'));
        for (let c = tok.startIndex; c < Math.min(tok.endIndex, text.length); c++) {
          if (/\s/.test(text[c]) || skipped(r, c)) continue;
          chars++;
          if (embedded !== inside(r, c)) {
            bad++;
            if (!firstMismatch) firstMismatch = { line: r + 1, col: c + 1, textmate: embedded, text: text.trim().slice(0, 100) };
          }
        }
      }
    }
    files++;
    if (firstMismatch) failures.push({ file, ...firstMismatch });
  }
  console.log(`files: ${files}  characters: ${chars}  mismatched: ${bad}  files with a mismatch: ${failures.length}`);
  for (const f of failures.slice(0, 25)) {
    console.log(`  ${f.file.split('anthropics/rattle/')[1]}:${f.line}:${f.col} textmate=${f.textmate}  ${f.text}`);
  }
  process.exitCode = failures.length ? 1 : 0;
}
main();
