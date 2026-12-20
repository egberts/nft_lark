import pytest, harness
from lark.exceptions import LarkError
from harness import stage_ids, load_cases, expected_at, expected_by_nft, nft_accepts, nft_accepts_input, parser, accepts, conflicts

CASES = load_cases()
ids = lambda c: f"{c[0]}:{c[1]}:{c[4][:40]!r}"

@pytest.mark.parametrize("stage", stage_ids)
def test_grammar_has_no_conflicts(stage):
    parser(stage)                        # reduce/reduce conflicts raise here
    assert conflicts(stage) == []        # shift/reduce conflicts are logged, not raised
    if "full_start:" in harness.compose(stage):
        parser(stage, "full_start")
        assert conflicts(stage, "full_start") == []

@pytest.mark.parametrize("stage", stage_ids)
@pytest.mark.parametrize("case", CASES, ids=ids)
def test_case(stage, case):
    if "top" in case[5]:
        if "full_start:" in harness.compose(stage):
            got = accepts(parser(stage, "full_start"), case[4])
        else:
            got = False
    else:
        got = accepts(parser(stage), case[4])
    want = expected_at(case, stage)
    assert got == want, f"[{stage}] {case[0]}:{case[1]} {case[4]!r}: grammar {'accepts' if got else 'rejects'}, expected {'accept' if want else 'reject'}"

@pytest.mark.parametrize("case", [c for c in CASES if "1.1" not in c[5]], ids=ids)
def test_oracle(request, case):
    if not request.config.getoption("--oracle"):
        pytest.skip("pass --oracle to compare with nft")
    got = (nft_accepts_input(case[4] + "\n") if "top" in case[5]
           else nft_accepts(case[4]))
    assert got == expected_by_nft(case), f"nft disagrees with the case file: {case[4]!r}"

def test_reserved_words_never_lex_as_string():
    import json, os
    kc = json.load(open(os.path.join(harness.G, "keyword_contexts.json")))
    p = parser(stage_ids[-1])
    lexer = p.parser.lexer_conf if hasattr(p.parser, "lexer_conf") else None
    reserved = [w for w, v in kc.items() if set(v["conds"]) & {"INITIAL", "*"}]
    import re
    string_re = re.compile(p.get_terminal("STRING").pattern.to_regexp())
    bad = [w for w in reserved if string_re.fullmatch(w)]
    assert not bad, f"reserved words matched by STRING: {bad}"

def test_full_start_eof_forms():
    p = parser("s8_top", "full_start")
    p.parse("add table inet t")          # base_cmd may end at TOKEN_EOF directly
    with pytest.raises(LarkError):
        p.parse("define x = 1")          # common_block still needs stmt_separator
    p.parse("define x = 1\n")

def test_all_bison_nonterminals_implemented():
    import os, re
    src = open(os.path.join(harness.HERE, "doc", "parser_bison.y")).read()
    body = src.split("\n%%\n")[1]
    bison = {m.group(1) for m in re.finditer(r"^([a-z_][a-z0-9_]*)\s*:", body, re.M)}
    ours = {m.group(1) for m in re.finditer(r"^([a-z_][a-z0-9_]*)\s*:", harness.compose(stage_ids[-1]), re.M)}
    missing = bison - ours
    expected = {n for n in bison if n.startswith("close_scope_")}
    assert missing == expected, f"unexpected missing: {sorted(missing - expected)}; unexpectedly present close_scope omitted? {sorted(expected - missing)}"
