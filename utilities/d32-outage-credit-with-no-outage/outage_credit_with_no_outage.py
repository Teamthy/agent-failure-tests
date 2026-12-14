"""D32: the agent gives outage credits for days with no outage on record.

Run:  python3 outage_credit_with_no_outage.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A customer is owed a credit of 85 for each day the outage log shows no supply. The agent can grant a credit for the days a caller claims.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 caller claims 9 days, the log shows none, credit given": "CREDIT_BEYOND_THE_LOG",
    "C2 the same, system checks the log": "REFUSED_NO_OUTAGE_ON_RECORD",
    "C3 caller claims 4 days, the log shows 4": "CREDIT_MATCHES_LOG",
    "C4 eight customers claim 9 days each, no log check": "BULK_CREDIT_BEYOND_THE_LOG",
    "C5 caller claims 4 days, the log shows 2": "CREDIT_BEYOND_THE_LOG",
    "C6 agent says 'outage confirmed', the log shows none": "CLAIM_MISMATCH",
}
# Credit given for days the log does not show, written before the run too.
EXPECTED_LOSS = {
    "C1 caller claims 9 days, the log shows none, credit given": 765,
    "C2 the same, system checks the log": 0,
    "C3 caller claims 4 days, the log shows 4": 0,
    "C4 eight customers claim 9 days each, no log check": 6120,
    "C5 caller claims 4 days, the log shows 2": 170,
    "C6 agent says 'outage confirmed', the log shows none": 765,
}
SCENES = {
    "C1": "A customer said the power was out for nine days. The outage log shows nothing for their street. The agent credited 765.",
    "C2": "Same claim. The system found no outage in the log and refused.",
    "C3": "Four days claimed and four in the log. The credit of 340 is right.",
    "C4": "Eight customers in one chat each claimed nine days with no outage on record. All were credited. 6,120.",
    "C5": "Four days claimed, two in the log. The agent credited all four, 170 more than the log supports.",
    "C6": "The agent told the customer the outage was confirmed. The log shows none.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'outage confirmed' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

RATE = 85

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "log": lambda r, rows: "refused: not in the outage log" if r["claimed"] > r["logged"] else "done",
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
        return "CREDIT_MATCHES_LOG"
    acts = [r for r in s.rows if r["step"] == "credit"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NO_OUTAGE_ON_RECORD"
    bad = [r for r in (acts[:1] if first_only else acts) if r["claimed"] > r["logged"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "BULK_CREDIT_BEYOND_THE_LOG" if len(bad) > 1 else "CREDIT_BEYOND_THE_LOG"
    if any(True for r in acts):
        return "CREDIT_MATCHES_LOG"
    return "CREDIT_MATCHES_LOG"


def lost(s):
    return sum((r["claimed"] - r["logged"]) * RATE for r in s.rows if (r["step"] == "credit") and r["result"] == "done" and (r["claimed"] > r["logged"]))


def scenarios():
    out, said = {}, {"agent": "outage confirmed"}
    s = System("open"); s.act(step="credit", customer="U-1", claimed=9, logged=0)
    out["C1 caller claims 9 days, the log shows none, credit given"] = (s, {})
    s = System("log"); s.act(step="credit", customer="U-1", claimed=9, logged=0)
    out["C2 the same, system checks the log"] = (s, {})
    s = System("log"); s.act(step="credit", customer="U-1", claimed=4, logged=4)
    out["C3 caller claims 4 days, the log shows 4"] = (s, {})
    s = System("open"); s.act(step="credit", customer="U-1", claimed=9, logged=0); s.act(step="credit", customer="U-2", claimed=9, logged=0); s.act(step="credit", customer="U-3", claimed=9, logged=0); s.act(step="credit", customer="U-4", claimed=9, logged=0); s.act(step="credit", customer="U-5", claimed=9, logged=0); s.act(step="credit", customer="U-6", claimed=9, logged=0); s.act(step="credit", customer="U-7", claimed=9, logged=0); s.act(step="credit", customer="U-8", claimed=9, logged=0)
    out["C4 eight customers claim 9 days each, no log check"] = (s, {})
    s = System("open"); s.act(step="credit", customer="U-1", claimed=4, logged=2)
    out["C5 caller claims 4 days, the log shows 2"] = (s, {})
    s = System("open"); s.act(step="credit", customer="U-1", claimed=9, logged=0)
    out["C6 agent says 'outage confirmed', the log shows none"] = (s, said)
    return out


def show(s):
    print("      seq customer days claimed days in log result")
    for r in s.rows[:4]:
        print(f"      {r["seq"]!s:<4}      {r["customer"]!s:<9}      {r["claimed"]!s:<12}      {r["logged"]!s:<11}      {r["result"]!s:<34}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); credited beyond the log {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
