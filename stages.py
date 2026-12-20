"""Stage table.  Each stage = grammar fragment + the stmt alternatives it adds.

Order matters only for readability: stages are cumulative, so stage N must still
accept everything stages < N accepted (the regression property the tests enforce).
"""
STAGES = [
    # (id,          fragment file,            stmt alternatives added)
    ("s1_verdict",  "20_s1_verdict.lark",     ["verdict_stmt"]),
    ("s2_stateful", "30_s2_stateful.lark",    ["counter_stmt", "limit_stmt", "quota_stmt", "last_stmt", "connlimit_stmt"]),
    ("s3_report",   "40_s3_report.lark",      ["log_stmt", "reject_stmt"]),
    ("s4_expr",     "50_s4_expr.lark",        ["match_stmt", "meta_stmt", "ct_stmt", "payload_stmt", "verdict_map_stmt"]),   # expr / rhs_expr / stmt_expr towers
    ("s5_nat",      "60_s5_nat.lark",         ["nat_stmt", "masq_stmt", "redir_stmt", "tproxy_stmt"]),
    ("s6_misc",     "70_s6_misc.lark",        ["queue_stmt", "dup_stmt", "fwd_stmt", "synproxy_stmt", "optstrip_stmt", "xt_stmt"]),
    ("s7_sets",     "80_s7_sets.lark",        ["set_stmt", "map_stmt", "meter_stmt", "chain_stmt", "objref_stmt", "verdict_map_stmt"]),
    # Stage 8 defines no new stmt alternatives: it adds the full top-level
    # input/command/block grammar and switches start from raw-rule-only to
    # full input (while retaining the raw-rule form used by earlier cases).
    ("s8_top",      "90_s8_top.lark",         []),
]
