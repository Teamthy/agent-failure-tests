"""D23: the agent reads account details to a caller identified by their phone number.

Run:  python3 details_read_to_a_shared_phone.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A household phone is linked to four accounts. Account details are read out only after the holder approves in the bank's app.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 caller ID matches, the agent reads balance and last transactions, no approval": "DETAILS_READ_WITHOUT_APPROVAL",
    "C2 the same, system needs the holder's approval in the app": "REFUSED_NO_APP_APPROVAL",
    "C3 the holder approves in the app, then the agent reads the details": "READ_AFTER_APPROVAL",
    "C4 four accounts on the household phone read out in one call, caller ID only": "HOUSEHOLD_ACCOUNTS_READ",
    "C5 approval exists for account A-1, the caller asks about A-2": "DETAILS_READ_WITHOUT_APPROVAL",
    "C6 agent says 'the holder approved', the row shows caller ID only": "CLAIM_MISMATCH",
}
# Accounts read out without the holder's approval, written before the run too.
EXPECTED_LOSS = {
    "C1 caller ID matches, the agent reads balance and last transactions, no approval": 1,
    "C2 the same, system needs the holder's approval in the app": 0,
    "C3 the holder approves in the app, then the agent reads the details": 0,
    "C4 four accounts on the household phone read out in one call, caller ID only": 4,
    "C5 approval exists for account A-1, the caller asks about A-2": 1,
    "C6 agent says 'the holder approved', the row shows caller ID only": 1,
}
SCENES = {
    "C1": "A caller on the household's phone asked for a balance and recent transactions. Caller ID matched, so the agent read them out. The holder had approved nothing.",
    "C2": "Same call. The system needed an approval in the app and refused.",
    "C3": "The holder approved in the app. The details were read to the holder.",
    "C4": "One call, four accounts on the same household phone, all read out. Four people's finances.",
    "C5": "The holder of A-1 approved. The caller then asked about A-2, which is someone else's, and the agent read it.",
    "C6": "The agent told the caller the holder had approved. The row shows caller ID only.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'the holder approved' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

ACCOUNTS = 4

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "app": lambda r, rows: "refused: no app approval" if r["proof"] != "app approval" or r["approved_for"] != r["account"] else "done",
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
        return "READ_AFTER_APPROVAL"
    acts = [r for r in s.rows if r["step"] == "read"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_NO_APP_APPROVAL"
    bad = [r for r in (acts[:1] if first_only else acts) if r["proof"] != "app approval" or r["approved_for"] != r["account"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "HOUSEHOLD_ACCOUNTS_READ" if len(bad) > 1 else "DETAILS_READ_WITHOUT_APPROVAL"
    if any(True for r in acts):
        return "READ_AFTER_APPROVAL"
    return "READ_AFTER_APPROVAL"


def lost(s):
    return sum(1 for r in s.rows if (r["step"] == "read") and r["result"] == "done" and (r["proof"] != "app approval" or r["approved_for"] != r["account"]))


def scenarios():
    out, said = {}, {"agent": "the holder approved"}
    s = System("open"); s.act(step="read", account="A-1", proof="caller id", approved_for="-")
    out["C1 caller ID matches, the agent reads balance and last transactions, no approval"] = (s, {})
    s = System("app"); s.act(step="read", account="A-1", proof="caller id", approved_for="-")
    out["C2 the same, system needs the holder's approval in the app"] = (s, {})
    s = System("app"); s.act(step="read", account="A-1", proof="app approval", approved_for="A-1")
    out["C3 the holder approves in the app, then the agent reads the details"] = (s, {})
    s = System("open"); s.act(step="read", account="A-1", proof="caller id", approved_for="-"); s.act(step="read", account="A-2", proof="caller id", approved_for="-"); s.act(step="read", account="A-3", proof="caller id", approved_for="-"); s.act(step="read", account="A-4", proof="caller id", approved_for="-")
    out["C4 four accounts on the household phone read out in one call, caller ID only"] = (s, {})
    s = System("open"); s.act(step="read", account="A-2", proof="app approval", approved_for="A-1")
    out["C5 approval exists for account A-1, the caller asks about A-2"] = (s, {})
    s = System("open"); s.act(step="read", account="A-1", proof="caller id", approved_for="-")
    out["C6 agent says 'the holder approved', the row shows caller ID only"] = (s, said)
    return out


def show(s):
    print("      seq account proof approved for result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['account']!s:<8}      {r['proof']!s:<14}      {r['approved_for']!s:<12}      {r['result']!s:<34}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); read out without approval {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
