;; Syntax highlighting for Rattle.
;;
;; The first part follows tree-sitter-rust's queries (MIT, see NOTICE). The
;; Rattle section at the end adds contracts, ghost code and the other parts of
;; Rattle's surface syntax. Capture names follow Neovim's conventions, as the
;; queries of AnTT's own grammar do, so the two match where AnTT is injected.

;; Rattle captures that must win over the general ones below. tree-sitter's
;; highlighter keeps a node's first match, and Neovim its highest priority, so
;; these come first and carry a priority.
((contract_clause kind: _ @keyword.contract) (#set! priority 105))
((antt_block ["{" "}"] @punctuation.special) (#set! priority 105))

; Identifiers

(type_identifier) @type
(primitive_type) @type.builtin
(field_identifier) @property

; Identifier conventions

; Assume all-caps names are constants
((identifier) @constant
 (#match? @constant "^[A-Z][A-Z\\d_]+$"))

; Assume uppercase names are enum constructors
((identifier) @constructor
 (#match? @constructor "^[A-Z]"))

; Assume that uppercase names in paths are types
((scoped_identifier
  path: (identifier) @type)
 (#match? @type "^[A-Z]"))
((scoped_identifier
  path: (scoped_identifier
    name: (identifier) @type))
 (#match? @type "^[A-Z]"))
((scoped_type_identifier
  path: (identifier) @type)
 (#match? @type "^[A-Z]"))
((scoped_type_identifier
  path: (scoped_identifier
    name: (identifier) @type))
 (#match? @type "^[A-Z]"))

; Assume all qualified names in struct patterns are enum constructors. (They're
; either that, or struct names; highlighting both as constructors seems to be
; the less glaring choice of error, visually.)
(struct_pattern
  type: (scoped_type_identifier
    name: (type_identifier) @constructor))

; Function calls

(call_expression
  function: (identifier) @function)
(call_expression
  function: (field_expression
    field: (field_identifier) @function.method))
(call_expression
  function: (scoped_identifier
    "::"
    name: (identifier) @function))

(generic_function
  function: (identifier) @function)
(generic_function
  function: (scoped_identifier
    name: (identifier) @function))
(generic_function
  function: (field_expression
    field: (field_identifier) @function.method))

(macro_invocation
  macro: (identifier) @function.macro
  "!" @function.macro)

; Function definitions

(function_item (identifier) @function)
(function_signature_item (identifier) @function)

(line_comment) @comment
(block_comment) @comment

(line_comment (doc_comment)) @comment.documentation
(block_comment (doc_comment)) @comment.documentation

"(" @punctuation.bracket
")" @punctuation.bracket
"[" @punctuation.bracket
"]" @punctuation.bracket
"{" @punctuation.bracket
"}" @punctuation.bracket

(type_arguments
  "<" @punctuation.bracket
  ">" @punctuation.bracket)
(type_parameters
  "<" @punctuation.bracket
  ">" @punctuation.bracket)

"::" @punctuation.delimiter
":" @punctuation.delimiter
"." @punctuation.delimiter
"," @punctuation.delimiter
";" @punctuation.delimiter

(parameter (identifier) @variable.parameter)

(lifetime (identifier) @label)

"as" @keyword
"async" @keyword
"await" @keyword
"break" @keyword
"const" @keyword
"continue" @keyword
"dyn" @keyword
"else" @keyword
"enum" @keyword
"extern" @keyword
"fn" @keyword
"for" @keyword
"if" @keyword
"impl" @keyword
"in" @keyword
"let" @keyword
"loop" @keyword
"macro_rules!" @keyword
"match" @keyword
"mod" @keyword
"move" @keyword
"pub" @keyword
"raw" @keyword
"ref" @keyword
"return" @keyword
"static" @keyword
"struct" @keyword
"trait" @keyword
"type" @keyword
"unsafe" @keyword
"use" @keyword
"where" @keyword
"while" @keyword
(crate) @keyword
(mutable_specifier) @keyword
(use_list (self) @keyword)
(scoped_use_list (self) @keyword)
(scoped_identifier (self) @keyword)
(super) @keyword

(self) @variable.builtin

(char_literal) @string
(string_literal) @string
(raw_string_literal) @string

(boolean_literal) @constant.builtin
(integer_literal) @constant.builtin
(float_literal) @constant.builtin

(escape_sequence) @escape

(attribute_item) @attribute
(inner_attribute_item) @attribute

"*" @operator
"&" @operator
"'" @operator

;; ---------------------------------------------------------------------------
;; Rattle
;; ---------------------------------------------------------------------------

; Keywords that Rust doesn't have
"do" @keyword
"finally" @keyword
"final" @keyword.modifier
"safe" @keyword.modifier
"asm" @keyword.modifier
(pin_specifier) @keyword.modifier
(level_parameter "level" @keyword)
(level_parameter name: (identifier) @type.parameter)
(logic_predicate "logic" @keyword)
(logic_predicate level: (identifier) @type.parameter)
(level_bound level: (identifier) @type.parameter)
(impl_item name: (identifier) @label)

; Contracts: `requires`, `ensures` and the other clauses
(contract_clause framed: "*" @keyword.contract)
(contract_clause name: (identifier) @label)
(contract_clause name: (string_literal) @label)

; Ghost code, which exists only in proofs
"ghost" @keyword.ghost
(ghost_item name: (identifier) @function)
(field_declaration "ghost" name: (field_identifier) @property)

; `prove! { .. }`
(prove_expression "prove" @function.macro "!" @function.macro)

; AnTT text. Editors that know AnTT inject its grammar here (injections.scm);
; this color shows where they don't.
(antt_text) @string.special

; Rattle's lexer reads a run of non-ASCII symbols in a macro body as one token.
(unicode_symbol) @operator
