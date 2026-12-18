# Design notes

These notes explain how tree-sitter-rattle is built and why, for anyone changing it.

## The problem

A tree-sitter grammar has to give one tree for every file, at editor speed, incrementally, and with useful error recovery. Rattle makes that harder in three ways:

1. **Two languages in one file.** A contract's braces hold AnTT, a proof language with its own comments (`--`, `{- -}`), strings and escaped names (`«…»`). A `}` inside any of these must not close the contract. Get this wrong and everything after the first such brace is parsed wrongly.
2. **Many keywords, some contextual.** `requires`, `ensures`, `ghost`, `do` and `final` are keywords in every `.rt` file. `spec`, `total_if`, `level`, `logic`, `pin`, `safe` and `asm` are keywords only in certain positions, and are ordinary names elsewhere.
3. **No released grammar to copy.** The compiler's grammar is written in AnTT (`rattle/compiler/syntax/specs/Grammar/*.antt`) as a parser that never backtracks. tree-sitter's is a GLR parser generated from JavaScript. The rules have to be translated, not copied.

## Starting point

Rattle's surface syntax is a Rust dialect: its types, expressions, patterns, macros and items follow Rust's. tree-sitter-rust has handled those for years, so this grammar extends it rather than starting again. Starting again would mean re-solving problems tree-sitter-rust already solves, such as generics against comparison operators, and struct literals in conditions.

The cost is that Rust's choices come along, and some don't fit Rattle. Those are changed where the corpus shows a difference: for example `associated_type` is folded into `type_item`, and `gen`, `try` and `yield` are reserved.

The baseline is useful in itself: unchanged tree-sitter-rust parses 47.3% of Rattle's files cleanly. The 52.7% that fail is exactly the gap this grammar closes.

## AnTT text: an external scanner

tree-sitter's generated lexer can't count braces, so `antt_text` is an external token, scanned in `src/scanner.c`. The scanner copies the state machine of `rattle/compiler/syntax/specs/AnttText.antt`:

| Mode | Entered by | Left by | Braces count? |
|---|---|---|---|
| Gap | start, or a delimiter | a word character | yes |
| Word | a word character | a delimiter | yes |
| Block comment | `{-` | the matching `-}` (these nest) | no |
| Line comment | `--`, in Gap only | end of line | no |
| String | `"` | `"` or end of line (`\` escapes) | no |
| Escaped name | `«` | `»` or end of line | no |

A byte literal such as `b'}'` is a word, and its brace doesn't count.

The token stops before the `}` that closes depth 1. Whitespace at either end stays outside the token, so injected AnTT starts at its first character.

Because the scanner is the one piece every later step depends on, `tools/consistency_check.py` implements the same spec a second time, in Python, from `AnttText.antt` rather than from the C code. Every AnTT block in the corpus must end at the same byte under both implementations.

## Keywords

There are three kinds of word:

- **Reserved** (`KEYWORDS` and `RESERVED_WORDS` in `grammar.js`) use tree-sitter's `reserved` sets, so they can never be identifiers. This matches the compiler, whose test `tests/errors/modules/contract_words.rt` expects `let requires = 1;` to fail. Lifetimes and labels use an empty set (`after_quote`), so `'static` still works.
- **Contextual** (`CONTEXTUAL_WORDS`: `pin`, `level`, `logic`, `safe`, `asm`, `finally`, `prove`, `raw`) are string tokens in the rules where they mean something. They are also listed in `_reserved_identifier`, an alias back to `identifier`, so they still work as names. tree-sitter lexes a keyword only where the parse table has an action for it, and falls back to the identifier otherwise.
- **Clause words** (`spec`, `total_if`, `panics_only_if`, `always`, `canceled`) are deliberately not in `_reserved_identifier`. The bug behind that decision:

  > `where_clause` is `prec.right`. After `where T: X,` the parser could either reduce the `where` clause and start a `total_if` clause, or shift `total_if` as the first type of another predicate, through the reserved-identifier alias. Right associativity chose the shift, silently. So `fn f() where T: X, total_if { .. }` misparsed, and the corpus check showed it across the standard library, for example in `std/src/thread.rt` and `std/src/io/streams.rt`.

  Rattle's own lookahead (`at_clause` in `Lookahead.antt`) treats a clause word at that position as a clause, never as a name. Taking the clause words out of the alias does the same here.

## Conflicts

Each GLR conflict added to `conflicts` has a comment explaining why. Each precedence choice has a case in `test/corpus/`:

- `unsafe extern "C"` starts either a block or a function: `[foreign_mod_item, function_modifiers]`.
- `fn(&pin const x)` is a type or a parameter named `x`: `[_type, pin_pattern]`.
- `pin!(…)` is a macro, not a `pin` modifier on `!`: `pin_specifier` has precedence -1.
- `impl !Send for T`: the polarity sits inside the trait part, with precedence 1, so `!` isn't read as the never type.
- `l >= m` in a `where` clause binds tighter than assignment.
- `for<'a> fn(..)` must stay a function type. A higher-ranked bound is allowed only on the right of a `+`, as in `impl A + for<'a> B<'a>`.

## Highlighting and injection

`queries/injections.scm` injects AnTT into every `antt_text`. AnTT's tree-sitter grammar, in Rattle's repository, reads a single term on its own for exactly this use. Captures that must win over generic ones come first in `highlights.scm` and carry `(#set! priority 105)`. That way they win both in tree-sitter's highlighter, where a node keeps its first match, and in Neovim, where the highest priority wins.

## VS Code

VS Code doesn't run tree-sitter, so the extension has a TextMate grammar. Regular expressions can't count braces either, so contract bodies are a `begin`/`end` region with a recursive rule for nested braces. AnTT's comments, strings and escaped names are matched before braces, and AnTT's own TextMate grammar colours the rest.

Two grammars with two engines can drift apart. `editors/vscode/test/differential.js` therefore runs VS Code's real tokenizer (vscode-textmate with Oniguruma) over the whole corpus, and compares every non-blank character with tree-sitter's answer. Macro bodies are left out of the comparison: there the TextMate grammar highlights contracts that tree-sitter keeps as raw tokens.

## Testing against the compiler without the compiler

Building Rattle's compiler takes 4 to 6 hours on 12 cores and 32 GB, more than this project's CI or development machine had. But the compiler's verdicts are in the repository: each error test's `.stderr` file. `tools/compiler_agreement.py` picks out the tests whose errors are syntax errors, and checks that the grammar reports an error on each line the compiler names. That gives a check against the real compiler without building it.

## Limits and next steps

- **Clause structure inside AnTT.** Contract bodies are one `antt_text` token, structured only by injection. Field-level navigation (for example "go to the `ensures` named `hit`") works; AnTT-level navigation depends on the AnTT grammar.
- **Error recovery** is tree-sitter's default. Rattle's compiler recovers by item; matching that would make partial files read better while typing.
- **Tracking upstream.** Rattle is a research preview, so its syntax will change. Running `tools/verify.sh` against a newer checkout shows exactly what changed. Update the pinned commit in CI after each upstream release.
