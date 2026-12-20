# nft_rule: standalone Lark grammar for nftables parser_bison.y

Grows `stmt` and top-level syntax in stages, each stage a grammar fragment plus a
case file, so a later stage cannot silently break an earlier one.

    grammar/00_lexical.lark   GENERATED from scanner.l: 383 keyword tokens (389 spellings), 161 reserved words
    grammar/10_base.lark      raw-rule entry `start` / rule / stmt_list / comment_spec / identifier / literals
    grammar/15_expr_core.lark shared expression core (values, verdicts, flowtables), included in every stage
    grammar/16_expr_selectors.lark selector/meta/ct/payload/typeof expressions + set_block_expr/initializer_expr (from s4_expr)
    grammar/20_s1_verdict.lark  stage 1 (accept drop continue return jump goto)
    grammar/30_s2_stateful.lark stage 2 (counter limit quota last connlimit)
    grammar/40_s3_report.lark  stage 3 (log reject)
    grammar/50_s4_expr.lark    stage 4 (match expressions, meta/ct/payload, vmap)
    grammar/60_s5_nat.lark     stage 5 (snat/dnat, masquerade, redirect, tproxy)
    grammar/70_s6_misc.lark    stage 6 (queue, dup, fwd, synproxy, reset tcp option, xt)
    grammar/80_s7_sets.lark    stage 7 (sets/maps, meter, jump/goto blocks, objref)
    grammar/90_s8_top.lark     stage 8 (complete top-level input, commands, blocks, object configs)
    stages.py                 stage table (fragment + stmt alternatives it adds)
    harness.py                compose stages, build parser, conflict check, case loader, nft oracle
    tests/cases/*.cases       "<status> | <rule text>"
    tools/gen_lexical.py      scanner.l -> 00_lexical.lark

## Entry points
- `start` (all stages): a standalone rule body, as used by the staged case files.
- `full_start` (from stage `s8_top`): a complete nft top-level input (`parser_bison.y`
  `input`), built with `harness.parser(stage, "full_start")`.  It is kept separate
  because an initial `CT HELPER` / etc. state is ambiguous between a raw rule
  statement and a top-level command in LALR.

Bison's `close_scope_*` nonterminals are lexer-state-only actions and are omitted.
`common_block`'s `error stmt_separator` recovery rule is omitted, and the Bison
`line: base_cmd TOKEN_EOF` form is modeled by allowing a final `base_cmd` without a
separator.  All other nonterminals in `doc/parser_bison.y` are present once (with
`stmt` composed by the harness from the active stages).

## Run
    python3 -m pytest -q tests            # grammar only
    PATH=/usr/local/sbin:$PATH python3 -m pytest -q tests --oracle   # also compare every case with nft v1.1.7

## Case files
    ok | accept                    permanently valid
    fail | jump accept             permanently a syntax error (also in real nft)
    later:s4_expr | tcp dport 22 accept   rejected until that stage exists; real nft accepts it
    ok @1.1 | last                 @1.1 = skip the oracle (newer syntax or parser artifacts)
    later:s8_top @top | add table inet t  @top = complete input parsed with `full_start`
Tests for stage N run every case against the grammar composed of stages 1..N.
For `@top` cases the oracle checks the raw complete input instead of wrapping it
in an `add rule` body; the staged parser appends a newline just like other cases.

## Adding a stage
1. Write grammar/NN_sK_name.lark (keyword terminals already exist; just use the token names).
2. Add a row to stages.py with the stmt alternatives it contributes.
3. Add/adjust cases; run pytest. Zero new shift/reduce conflicts is part of the suite.

## Lexing model (why keywords are generated)
scanner.l rules with no start condition (or <*>) are active in every state, so those words
are reserved: they never lex as STRING and are never valid `identifier`s (`jump accept`
is a syntax error in nft). Words with explicit start conditions are only offered where the
parser expects them (Lark contextual lexer) and are otherwise ordinary STRINGs.
Known approximation: flex pops start conditions on parser reductions (close_scope_*); the
contextual lexer approximates that by parser state. Differences will show up as
oracle disagreements.

## Oracle caveat
The oracle is nft v1.1.7 in `/usr/local/sbin/nft`, matching `doc/parser_bison.y`.
Cases tagged `@1.1` skip the oracle (scanner/context artifacts, or compatibility
with older nft versions).
