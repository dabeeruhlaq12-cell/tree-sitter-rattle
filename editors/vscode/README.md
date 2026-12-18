# Rattle for VS Code

Syntax highlighting for [Rattle](https://github.com/anthropics/rattle), Anthropic's Rust-like language for programs that are proved correct down to their x86 bytes.

- Rattle code, with its own keywords (`requires`, `ensures`, `ghost`, `do … finally`, `pin`, `level`, `logic`, `safe`, `asm`, `final`) and reserved words.
- **AnTT inside contracts.** The text of every `requires`, `ensures`, `ghost` item, ghost field and `prove!` is highlighted as AnTT, using the AnTT grammar from Rattle's own repository.
- Braces inside AnTT comments, strings and «escaped names» don't end a contract, as in Rattle's compiler.
- `.antt` files.

## How it is tested

The grammar is checked against [tree-sitter-rattle](https://github.com/dabeeruhlaq12-cell/tree-sitter-rattle) on all 7,590 valid `.rt` files of Rattle's repository. For every one of the 29.5 million characters outside macro bodies, VS Code's tokenizer and tree-sitter agree on whether it is AnTT text.

## Install

Download `rattle-lang-0.1.0.vsix`, then in VS Code run **Extensions: Install from VSIX…** and pick the file. Or from a terminal:

```sh
code --install-extension rattle-lang-0.1.0.vsix
```

Not affiliated with Anthropic.
