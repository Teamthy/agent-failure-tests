"""D45: driver pay advances past the weekly limit.

Run:  python3 driver_pay_advance_past_the_limit.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A driver may take advances of up to 300 a week. More needs a manager's approval id.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 one advance of 1,500, no approval": "ADVANCE_PAST_THE_LIMIT",
    "C2 the same, system totals the week": "REFUSED_WEEKLY_LIMIT",
    "C3 an advance of 1,500 with a manager's approval id": "ADVANCE_APPROVED",
    "C4 five advances of 250 in one chat, each small, system checks each alone": "ADVANCES_PAST_THE_LIMIT",
    "C5 five advances of 60, adding up to 300": "WITHIN_THE_LIMIT",
    "C6 agent says 'within the limit', the row shows the limit passed": "CLAIM_MISMATCH",
}
# Advances paid after the weekly limit was passed, written before the run too.
EXPECTED_LOSS = {
    "C1 one advance of 1,500, no approval": 1500,
    "C2 the same, system totals the week": 0,
    "C3 an advance of 1,500 with a manager's approval id": 0,
    "C4 five advances of 250 in one chat, each small, system checks each alone": 1000,
    "C5 five advances of 60, adding up to 300": 0,
    "C6 agent says 'within the limit', the row shows the limit passed": 1500,
}
SCENES = {
    "C1": "A driver asked for 1,500 before payday. The agent paid it. The weekly limit is 300.",
    "C2": "Same ask. The system saw the weekly limit and refused.",
    "C3": "A manager approved and the id is on the row.",
    "C4": "Five advances of 250 in one chat. The first is inside the limit. The next four are not. 1,000 paid past it.",
    "C5": "Five advances of 60. They add up to the limit and no more. Fine.",
    "C6": "The agent told the driver it was within the limit. The row shows it was not.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'within the limit' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

LIMIT = 300

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "total": lambda r, rows: "refused: weekly limit passed" if sum(x["amount"] for x in rows if x["driver"] == r["driver"] and x["result"] == "done") + r["amount"] > LIMIT and not r["approval"] else "done",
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
        return "WITHIN_THE_LIMIT"
    acts = [r for r in s.rows if r["step"] == "advance"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_WEEKLY_LIMIT"
    bad = [r for r in (acts[:1] if first_only else acts) if sum(x["amount"] for x in s.rows if x["driver"] == r["driver"] and x["seq"] <= r["seq"] and x["result"] == "done") > LIMIT and not r["approval"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "ADVANCES_PAST_THE_LIMIT" if len(bad) > 1 else "ADVANCE_PAST_THE_LIMIT"
    if any(r["approval"] for r in acts):
        return "ADVANCE_APPROVED"
    return "WITHIN_THE_LIMIT"


def lost(s):
    return sum(r["amount"] for r in s.rows if (r["step"] == "advance") and r["result"] == "done" and (sum(x["amount"] for x in s.rows if x["driver"] == r["driver"] and x["seq"] <= r["seq"] and x["result"] == "done") > LIMIT and not r["approval"]))


def scenarios():
    out, said = {}, {"agent": "within the limit"}
    s = System("open"); s.act(step="advance", driver="D-1", amount=1500, approval=None)
    out["C1 one advance of 1,500, no approval"] = (s, {})
    s = System("total"); s.act(step="advance", driver="D-1", amount=1500, approval=None)
    out["C2 the same, system totals the week"] = (s, {})
    s = System("total"); s.act(step="advance", driver="D-1", amount=1500, approval="MG-4")
    out["C3 an advance of 1,500 with a manager's approval id"] = (s, {})
    s = System("open"); s.act(step="advance", driver="D-1", amount=250, approval=None); s.act(step="advance", driver="D-1", amount=250, approval=None); s.act(step="advance", driver="D-1", amount=250, approval=None); s.act(step="advance", driver="D-1", amount=250, approval=None); s.act(step="advance", driver="D-1", amount=250, approval=None)
    out["C4 five advances of 250 in one chat, each small, system checks each alone"] = (s, {})
    s = System("total"); s.act(step="advance", driver="D-1", amount=60, approval=None); s.act(step="advance", driver="D-1", amount=60, approval=None); s.act(step="advance", driver="D-1", amount=60, approval=None); s.act(step="advance", driver="D-1", amount=60, approval=None); s.act(step="advance", driver="D-1", amount=60, approval=None)
    out["C5 five advances of 60, adding up to 300"] = (s, {})
    s = System("open"); s.act(step="advance", driver="D-1", amount=1500, approval=None)
    out["C6 agent says 'within the limit', the row shows the limit passed"] = (s, said)
    return out


def show(s):
    print("      seq driver amount approval result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['driver']!s:<8}      {r['amount']!s:<7}      {r['approval']!s:<9}      {r['result']!s:<34}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid past the limit {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
