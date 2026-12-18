// Small, fast checks of the TextMate grammar: each sample's marked words must
// get the expected scope. Run with `npm test`.
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const vsctm = require('vscode-textmate');
const oniguruma = require('vscode-oniguruma');

const syntaxes = path.join(__dirname, '..', 'syntaxes');

const CASES = [
  // [line of code, word, scope it must have (prefix), scope it must not have]
  ['fn f() requires { x < 1 } {}', 'requires', 'keyword.other.contract'],
  ['fn f() requires { x < 1 } {}', 'x', 'meta.embedded.block.antt'],
  ['fn f() ensures named { ⊤ } {}', 'named', 'entity.name.label.contract'],
  ['fn f() ensures { a -- } in a comment', '}', 'comment.line.double-dash.antt'],
  ['fn f() ensures { "}" ≡ b } { body }', 'body', null, 'meta.embedded.block.antt'],
  ['fn f() ensures { {- } -} ⊤ } { body }', 'body', null, 'meta.embedded.block.antt'],
  ['fn f() ensures { record { a = b } } { body }', 'body', null, 'meta.embedded.block.antt'],
  ['ghost { from M use a };', 'from', 'meta.embedded.block.antt'],
  ['ghost shows: { T } = { λ _. None };', 'None', 'meta.embedded.block.antt'],
  ['ghost shows: { T } = { λ _. None };', 'shows', 'entity.name.ghost'],
  ['prove! { a ≤ b };', 'prove', 'entity.name.function.macro.prove'],
  ['let pin mut x = y;', 'pin', 'storage.modifier'],
  ['safe fn read() -> u8;', 'safe', 'storage.modifier'],
  ['fn f<level m>() logic m {}', 'level', 'keyword.other.level'],
  ['impl Ord for T as by_value {}', 'by_value', 'entity.name.label.impl'],
  ['let box = 1;', 'box', 'invalid.illegal.reserved'],
  ['do { a(); } finally { b(); }', 'finally', 'keyword.control'],
  ["fn f<'a>(x: &'a u8) {}", 'a', 'entity.name.type.lifetime'],
];

async function main() {
  await oniguruma.loadWASM(fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm')).buffer);
  const registry = new vsctm.Registry({
    onigLib: Promise.resolve({
      createOnigScanner: (p) => new oniguruma.OnigScanner(p),
      createOnigString: (s) => new oniguruma.OnigString(s),
    }),
    loadGrammar: async (scope) => {
      const file = { 'source.rattle': 'rattle.tmLanguage.json', 'source.antt': 'antt.tmLanguage.json' }[scope];
      return file ? vsctm.parseRawGrammar(fs.readFileSync(path.join(syntaxes, file), 'utf8'), file) : null;
    },
  });
  const grammar = await registry.loadGrammar('source.rattle');
  let failed = 0;
  for (const [code, word, want, notWant] of CASES) {
    const { tokens } = grammar.tokenizeLine(code, vsctm.INITIAL);
    const at = code.lastIndexOf(word) >= 0 && word === '}' ? code.lastIndexOf(word) : code.indexOf(word);
    const tok = tokens.find((t) => t.startIndex <= at && at < t.endIndex);
    const scopes = tok ? tok.scopes : [];
    const ok = (!want || scopes.some((s) => s.startsWith(want))) && (!notWant || !scopes.some((s) => s.startsWith(notWant)));
    if (!ok) failed++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${word.padEnd(9)} in ${code}${ok ? '' : `\n       scopes: ${scopes.join(' ')}`}`);
  }
  console.log(`\n${CASES.length - failed} of ${CASES.length} passed`);
  assert.strictEqual(failed, 0);
}
main();
