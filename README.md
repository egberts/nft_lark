# nft_rule: standalone Lark grammar for the nftables `rule` semantic

Grows `stmt` in stages, each stage a grammar fragment plus a case file, so a later
stage cannot silently break an earlier one.

    grammar/00_lexical.lark   GENERATED from scanner.l: 383 keyword tokens (389 spellings), 161 reserved words
    grammar/10_base.lark      start / rule / stmt_list / comment_spec / identifier / literals
    grammar/20_s1_verdict.lark  stage 1 (accept drop continue return jump goto)
    grammar/30_s2_stateful.lark stage 2 (counter limit quota last connlimit)
    stages.py                 stage table (fragment + stmt alternatives it adds)
    harness.py                compose stages, build parser, conflict check, case loader, nft oracle
    tests/cases/*.cases       "<status> | <rule text>"
    tools/gen_lexical.py      scanner.l -> 00_lexical.lark

## Run
    python3 -m pytest -q tests            # grammar only
    python3 -m pytest -q tests --oracle   # also compare every case with the installed nft

## Case files
    ok | accept                    permanently valid
    fail | jump accept             permanently a syntax error (also in real nft)
    later:s4_expr | tcp dport 22 accept   rejected until that stage exists; real nft accepts it
    ok @1.1 | last                 @1.1 = skip the oracle (syntax newer than installed nft)
Tests for stage N run every case against the grammar composed of stages 1..N.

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
The installed nft is v1.0.9; your parser_bison.y is newer (destroy, last, tunnel, ...).
Cases using newer syntax need `@1.1`.
