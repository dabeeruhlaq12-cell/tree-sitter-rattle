;; The text of a contract, a ghost item or a `prove!` is AnTT, which has a
;; tree-sitter grammar of its own in Rattle's repository (antt/editors/tree-sitter).
((antt_text) @injection.content
 (#set! injection.language "antt"))

;; As in tree-sitter-rust: a macro's arguments are usually Rattle code.
((macro_invocation
  (token_tree) @injection.content)
 (#set! injection.language "rattle")
 (#set! injection.include-children))

((macro_rule
  (token_tree) @injection.content)
 (#set! injection.language "rattle")
 (#set! injection.include-children))
