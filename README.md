# tree-sitter-rattle

A [tree-sitter](https://tree-sitter.github.io) grammar for **Rattle**, the Rust-like, dependently typed language that [Anthropic released on 17 December 2026](https://github.com/anthropics/rattle) for programs that are proved correct down to their x86 bytes. It also includes a VS Code extension and a browser playground.

Rattle shipped with editor support for its proof language, AnTT, but none for `.rt` files. This grammar adds that: highlighting, code navigation, folding and a syntax tree for every Rattle construct. That includes `requires`/`ensures` contracts, ghost code, `prove!`, levels and pinning. The AnTT text inside each contract is highlighted by AnTT's own grammar.

![The playground: Rattle source with AnTT highlighted inside its contracts, beside the live syntax tree](docs/playground.png)

```rattle
#[total]
pub fn find(items: &[u32], key: u32) -> Option<usize>
    ensures hit { (i : ℕ) → result ≡ Some i → item_at items.now i ≡ Some key }
    ensures miss { result ≡ None → (i : ℕ) → item_at items.now i ≢ Some key }
{
    ...
}
```

## Results

Measured against Anthropic's repository at commit [`3237c14`](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56). `tools/verify.sh` reproduces every number here.

| | |
|---|---|
| `.rt` files parsed with no error | **7,590 of 7,590** valid files, 42 MB |
| Files that should fail | All 3 of Rattle's syntax-error tests fail, at the compiler's first error |
| The same files with tree-sitter-rust, as a baseline | 47.3% parse |
| AnTT blocks checked against an independent port of the compiler's spec | 95,656, no difference |
| Contract keywords checked for their place in the tree | 92,714, none misplaced |
| Characters on which VS Code and tree-sitter agree about AnTT text | 29,489,224 of 29,489,224 |
| tree-sitter-rust's own tests still parsed | 147 of 148 (the other uses `macro!`, a reserved word in Rattle) |
| Speed | 10.5 MB/s (all of Anthropic's Rattle source in 4 seconds) |

## Use it

**In the browser.** Open the [playground](https://dabeeruhlaq12-cell.github.io/tree-sitter-rattle/), which `.github/workflows/pages.yml` builds from `playground/`. To run it locally, see [Development](#development).

**VS Code.** Build the extension with `cd editors/vscode && npx @vscode/vsce package`, then run **Extensions: Install from VSIX…**. It highlights `.rt` and `.antt` files, with AnTT inside contracts. See [editors/vscode](editors/vscode/README.md).

**Neovim** (0.11 or later, with nvim-treesitter):

```lua
require('nvim-treesitter.parsers').get_parser_configs().rattle = {
  install_info = { url = 'https://github.com/dabeeruhlaq12-cell/tree-sitter-rattle', files = { 'src/parser.c', 'src/scanner.c' } },
  filetype = 'rattle',
}
vim.filetype.add({ extension = { rt = 'rattle' } })
```

Then copy `queries/*.scm` to `queries/rattle/` on your runtime path. For AnTT inside contracts, also install the grammar in Rattle's `antt/editors/tree-sitter`, as its README describes.

**Helix**, in `languages.toml`:

```toml
[[language]]
name = "rattle"
scope = "source.rattle"
file-types = ["rt"]
comment-token = "//"
roots = ["MODULE.bazel"]

[[grammar]]
name = "rattle"
source = { git = "https://github.com/dabeeruhlaq12-cell/tree-sitter-rattle", rev = "main" }
```

Then run `hx --grammar fetch && hx --grammar build`, and copy `queries/` to `runtime/queries/rattle/`.

The Neovim and Helix settings follow each editor's documented steps for a new grammar, but I haven't run them in those editors yet.

**From code.** The usual tree-sitter bindings are included: Node (`import Rattle from 'tree-sitter-rattle'`), Python (`tree_sitter_rattle.language()`), Rust (`tree_sitter_rattle::LANGUAGE`), C, Go and Swift. The Node, Python and Rust bindings are tested.

## How it is verified

A grammar that only parses without errors can still build the wrong tree. So each layer below checks something different, and none of them trusts the parser it is testing.

1. **Expected trees** (`test/corpus/`): one or more hand-written cases for each Rattle construct, in tree-sitter's test format.
2. **The whole corpus** (`tools/corpus_check.py`): every `.rt` file in Anthropic's repository. Valid files must parse, and the files that Rattle's own tests mark as syntax errors must not.
3. **A second implementation of the spec** (`tools/consistency_check.py`): where an AnTT block ends decides everything after it. The compiler defines that in `AnttText.antt`. This port of it to Python shares no code with the C scanner, and must agree on every one of the 95,656 blocks. The same pass checks that `requires`, `ensures`, `ghost` and `prove` only ever appear in the nodes that give them their meaning.
4. **The compiler as the oracle** (`tools/compiler_agreement.py`): Rattle's error tests keep the compiler's expected output in `.stderr` files. For each test that has a syntax error, the grammar must report an error on the line where the compiler reports one.
5. **The VS Code grammar against the tree-sitter one** (`editors/vscode/test/differential.js`): VS Code's real tokenizer runs over the whole corpus. For each character, it must agree with tree-sitter on whether that character is AnTT text.
6. **Bindings and the browser**: binding tests for Node, Python and Rust, plus a headless-browser run of the playground.

## How it works

The grammar extends tree-sitter-rust with what Rattle adds, following the compiler's formal grammar in `rattle/compiler/syntax/specs/Grammar/*.antt`. The interesting parts, explained in [docs/DESIGN.md](docs/DESIGN.md):

- **AnTT text is lexed by an external scanner**, a state machine that copies the compiler's own rules. Braces in AnTT comments (`-- }`, `{- } -}`), strings and «escaped names» don't close a contract.
- **Keywords are reserved, contextual words are not.** `let requires = 1;` is an error, as in the compiler. A variable can still be named `spec`, `level` or `pin`, because those words are keywords only where Rattle expects them.
- **Precedence bugs found by measuring.** For example, a right-associative `where` clause silently swallowed the clause after a trailing comma. The corpus check found it; the design notes explain it.

### Differences from the compiler

- The compiler first skips a function's body by counting braces, so it requires an AnTT comment inside a body to balance its braces. This grammar reads the AnTT text directly and accepts such comments. One error test, `tests/errors/tests/swallowed.rt`, depends on this, so it is excluded from the agreement check.
- Macro bodies are token trees here, so contracts that a macro writes are not split into clauses. VS Code's grammar does highlight them as AnTT.
- Rattle's Rust dialect (`.rs` files) is out of scope.

## Development

```sh
npm install
npx tree-sitter generate && npx tree-sitter test   # grammar and expected trees
tools/verify.sh ../rattle                          # everything, against a checkout of anthropics/rattle
npm run wasm && (cd playground && npm install && ./build.sh && python3 -m http.server)
```

| Path | Contents |
|---|---|
| `grammar.js`, `src/scanner.c` | The grammar and its external scanner |
| `queries/` | Highlights, injections, locals, tags and folds |
| `test/corpus/` | Expected trees |
| `tools/` | The corpus, consistency and compiler checks |
| `editors/vscode/` | The VS Code extension and its tests |
| `playground/` | The browser playground |
| `docs/DESIGN.md` | Design notes |

## Credits

Built on [tree-sitter-rust](https://github.com/tree-sitter/tree-sitter-rust) (MIT) and Anthropic's [Rattle](https://github.com/anthropics/rattle) (Apache-2.0), whose formal grammar, AnTT grammars and test suite this project relies on. See [NOTICE](NOTICE).

Not affiliated with Anthropic. Apache-2.0.
