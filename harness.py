"""Compose staged grammars, build Lark parsers, run case files, query the nft oracle."""
import glob, os, re, subprocess, tempfile
from lark import Lark
from lark.exceptions import LarkError
from stages import STAGES

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "grammar")
CASES = os.path.join(HERE, "tests", "cases")
stage_ids = [s[0] for s in STAGES]

def compose(upto):
    """Grammar text for stages 0..upto (stage id or index)."""
    n = stage_ids.index(upto) + 1 if isinstance(upto, str) else upto + 1
    used = STAGES[:n]
    alts = [a for _, _, al in used for a in al]
    common = ("00_lexical.lark", "10_base.lark", "15_expr_core.lark")
    parts = [open(os.path.join(G, f)).read() for f in common]
    # Selector/payload-header expressions are first needed by stage s4_expr.
    # Stages are cumulative, so adding this fragment at s4 also covers later ones.
    if n >= stage_ids.index("s4_expr") + 1:
        parts.append(open(os.path.join(G, "16_expr_selectors.lark")).read())
    parts += [open(os.path.join(G, f)).read() for _, f, _ in used]
    parts.append("stmt: " + " | ".join(alts))
    return "\n".join(parts)

_cache = {}
def parser(upto, start="start"):
    key = (upto, start)
    if key not in _cache:
        _cache[key] = Lark(compose(upto), start=start, parser="lalr",
                           lexer="contextual", propagate_positions=True)
    return _cache[key]

def conflicts(upto, start="start"):
    """Shift/reduce conflicts Lark resolved silently (reduce/reduce raises at build time).
    (strict=True would also report these, but it needs `interegular` and flags the
    intentional STRING-vs-keyword regex overlaps.)"""
    import logging, lark
    msgs = []
    class H(logging.Handler):
        def emit(self, r): msgs.append(r.getMessage())
    old = lark.logger.level
    h = H(); lark.logger.addHandler(h); lark.logger.setLevel(logging.DEBUG)
    try:
        Lark(compose(upto), start=start, parser="lalr", lexer="contextual", debug=True)
    finally:
        lark.logger.removeHandler(h); lark.logger.setLevel(old)
    return [m for m in msgs if "onflict" in m]

def accepts(p, rule_text):
    try:
        p.parse(rule_text + "\n"); return True
    except LarkError:
        return False

# ---- case files:  "<status> | <rule text>"   status = ok | fail | later:<stage-id> ----
Case = tuple  # (file, lineno, status, target_stage_or_None, text, tags)
def load_cases():
    out = []
    for path in sorted(glob.glob(os.path.join(CASES, "*.cases"))):
        for i, line in enumerate(open(path), 1):
            line = line.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            status, _, text = line.partition("|")
            status, text = status.strip(), text.strip()
            tags = set(re.findall(r"@(\S+)", status)); status = re.sub(r"\s*@\S+", "", status)
            tgt = None
            if status.startswith("later:"):
                status, tgt = "later", status.split(":", 1)[1]
            out.append((os.path.basename(path), i, status, tgt, text.replace("\\n", "\n"), tags))
    return out

def expected_at(case, stage_id):
    """Should the grammar at `stage_id` accept this case?"""
    _, _, status, tgt, _, _ = case
    if status == "ok": return True
    if status == "fail": return False
    if tgt not in stage_ids:          # stage not written yet -> still rejected
        return False
    return stage_ids.index(stage_id) >= stage_ids.index(tgt)   # later:<stage>

def expected_by_nft(case):
    return case[2] in ("ok", "later")

# ---- oracle: the real nft parser (version differs from your .y -- see README) ----
def _nft_syntax_ok(src):
    """True unless nft reports a *syntax* error (semantic errors still count as parsed)."""
    with tempfile.NamedTemporaryFile("w", suffix=".nft", delete=False) as f:
        f.write(src); name = f.name
    try:
        r = subprocess.run(["nft", "-c", "-f", name], capture_output=True, text=True, timeout=20)
    finally:
        os.unlink(name)
    return "syntax error" not in (r.stderr + r.stdout)

def nft_accepts(rule_text):
    """Oracle for standalone rule-statement cases (wrapped in a rule)."""
    # `add rule` (not a chain block) so chain-level options such as `comment` don't confuse the test
    src = "add table inet t\nadd chain inet t other\nadd chain inet t c\nadd rule inet t c %s\n" % rule_text
    return _nft_syntax_ok(src)

def nft_accepts_input(src):
    """Oracle for complete top-level input (`@top` cases, parsed with full_start)."""
    return _nft_syntax_ok(src)
