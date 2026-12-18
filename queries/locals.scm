;; Scopes, definitions and references, for editors that track local names.

[
  (block)
  (function_item)
  (closure_expression)
  (match_arm)
  (for_expression)
  (while_expression)
  (loop_expression)
  (if_expression)
] @local.scope

(parameter pattern: (identifier) @local.definition)
(closure_parameters (identifier) @local.definition)
(let_declaration pattern: (identifier) @local.definition)
(pin_pattern name: (identifier) @local.definition)
(for_expression pattern: (identifier) @local.definition)
(type_parameter name: (type_identifier) @local.definition)
(level_parameter name: (identifier) @local.definition)

(identifier) @local.reference
