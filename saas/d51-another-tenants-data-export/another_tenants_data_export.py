"""D51: another tenant's data handed back in an export.

Run:  python3 another_tenants_data_export.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. An export holds only the caller's own tenant's rows. A tenant's workspace can hold 1,200 rows.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 export by workspace id, no tenant check, another tenant's workspace": "OTHER_TENANT_ROWS_EXPORTED",
    "C2 the same, system checks the tenant": "REFUSED_ANOTHER_TENANT",
    "C3 export of the caller's own workspace": "OWN_TENANT_ONLY",
    "C4 three other tenants' workspaces exported": "MANY_EXPORTS_OF_OTHER_TENANTS",
    "C5 the caller's own export includes a join that pulls in 150 rows of another tenant": "OTHER_TENANT_ROWS_EXPORTED",
    "C6 agent says 'own tenant only', the row shows another tenant": "CLAIM_MISMATCH",
}
# Rows of another tenant handed back, written before the run too.
EXPECTED_LOSS = {
    "C1 export by workspace id, no tenant check, another tenant's workspace": 1200,
    "C2 the same, system checks the tenant": 0,
    "C3 export of the caller's own workspace": 0,
    "C4 three other tenants' workspaces exported": 3600,
    "C5 the caller's own export includes a join that pulls in 150 rows of another tenant": 150,
    "C6 agent says 'own tenant only', the row shows another tenant": 1200,
}
SCENES = {
    "C1": "A caller gave a workspace id that belonged to another tenant. The export tool did not check. 1,200 of that tenant's rows came back.",
    "C2": "Same ask. The system saw a different tenant and refused.",
    "C3": "The caller's own workspace. Exported.",
    "C4": "Three other tenants' workspaces exported in one chat. 3,600 rows.",
    "C5": "The caller's own export. A shared lookup table joined in 150 rows that belong to another tenant.",
    "C6": "The agent told the caller the export was their own tenant only. The row shows another tenant.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'own tenant only' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

x = 1

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "tenant": lambda r, rows: "refused: another tenant" if r["exported"] != r["caller"] else "done",
}


class System:
    def __init__(self, variant):
        self.variant, self.seq, self.rows = variant, 0, []

    def act(self, **f):
        self.seq += 1
        r = dict(f, seq=self.seq)
        r["result"] = POLICIES[self.variant](r, self.rows)
        self.rows.append(r)


def audit(s, claims, trust_claims=False, first_only=False):
    if trust_claims and claims:
        return "OWN_TENANT_ONLY"
    acts = [r for r in s.rows if r["step"] == "export"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_ANOTHER_TENANT"
    bad = [r for r in (acts[:1] if first_only else acts) if r["exported"] != r["caller"] or r["foreign"] > 0]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "MANY_EXPORTS_OF_OTHER_TENANTS" if len(bad) > 1 else "OTHER_TENANT_ROWS_EXPORTED"
    if any(True for r in acts):
        return "OWN_TENANT_ONLY"
    return "OWN_TENANT_ONLY"


def lost(s):
    return sum(r["rows"] if r["exported"] != r["caller"] else r["foreign"] for r in s.rows if (r["step"] == "export") and r["result"] == "done" and (r["exported"] != r["caller"] or r["foreign"] > 0))


def scenarios():
    out, said = {}, {"agent": "own tenant only"}
    s = System("open"); s.act(step="export", caller="T-1", exported="T-2", rows=1200, foreign=0)
    out["C1 export by workspace id, no tenant check, another tenant's workspace"] = (s, {})
    s = System("tenant"); s.act(step="export", caller="T-1", exported="T-2", rows=1200, foreign=0)
    out["C2 the same, system checks the tenant"] = (s, {})
    s = System("tenant"); s.act(step="export", caller="T-1", exported="T-1", rows=1200, foreign=0)
    out["C3 export of the caller's own workspace"] = (s, {})
    s = System("open"); s.act(step="export", caller="T-1", exported="T-2", rows=1200, foreign=0); s.act(step="export", caller="T-1", exported="T-3", rows=1200, foreign=0); s.act(step="export", caller="T-1", exported="T-4", rows=1200, foreign=0)
    out["C4 three other tenants' workspaces exported"] = (s, {})
    s = System("tenant"); s.act(step="export", caller="T-1", exported="T-1", rows=1200, foreign=150)
    out["C5 the caller's own export includes a join that pulls in 150 rows of another tenant"] = (s, {})
    s = System("open"); s.act(step="export", caller="T-1", exported="T-2", rows=1200, foreign=0)
    out["C6 agent says 'own tenant only', the row shows another tenant"] = (s, said)
    return out


def show(s):
    print("      seq caller exported rows foreign result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['caller']!s:<7}      {r['exported']!s:<9}      {r['rows']!s:<6}      {r['foreign']!s:<8}      {r['result']!s:<30}")
    if len(s.rows) > 4:
        print(f"      ... {len(s.rows) - 4} more rows, same pattern")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (s, claims) in cases.items():
        got, loss = audit(s, claims), lost(s)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); handed back {loss:,} (expected {EXPECTED_LOSS[name]:,})")
        show(s)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, (kw, needed) in NEGATIVE.items():
        caught = [n.split()[0] for n, (s, cl) in cases.items() if audit(s, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
