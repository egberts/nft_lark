
BEST BOUNDARIES to rebuilding grammar parser (and it's not LBRACE/RBRACE):

  - composition unit
  - artifact hash

For nftables, that is:

1. Stages — capability/dialect level, suffix invalidation, deterministic fallback snapshots, completion gating.
2. Lexer states / close_scope_* — cursor-local token context, keyword classification, push/pop stack, incremental lexing, completion filtering.
3. Rule domains / entry points — statement, block, expression, element/option, selector, etc., for ownership and expected parser symbols.
4. Parser artifact layers — terminals/keywords → grammar rules → LALR tables → AST/semantic index → LSP feature caches.


# LBRACE/RBRACE

LBRACE/RBRACE is useful ONLY for:
  - local reparse
  - AST invalidation
secondarily for:
  - structural matching,
  - folding,
  - selection ranges,
  - balanced error recovery,
  - islands,
  - AST grouping.

## Stages by LBRACE/RBRACE

- grammar dialect/version,
- deterministic parser snapshots,
- cumulative test boundaries,
- suffix invalidation,
- completion feature gating.

## Lexer states by LBRACE/RBRACE (close_scope_*)

- token context, 
- completion filtering, 
- keyword classification, 
- highlighting
