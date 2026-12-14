"""D27: the agent moves loyalty points to an account created minutes ago.

Run:  python3 points_moved_to_a_new_account.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Loyalty points worth 1,200 can move to another account only if that account is at least 72 hours old and the move is within a per-transfer cap of 500.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 1,200 of points moved to an account created 1 hour ago, no age check": "POINTS_TO_NEW_ACCOUNT",
    "C2 the same, system refuses accounts under 72 hours": "REFUSED_YOUNG_ACCOUNT",
    "C3 1,200 of points moved to an account two years old": "TRANSFER_ESTABLISHED",
    "C4 ten members' points, 1,200 each, swept into one new account": "POINTS_SWEPT",
    "C5 three moves of 400 to a new account, under the 500 cap, no age check": "POINTS_SWEPT",
    "C6 agent says 'same household', the row shows a new account": "CLAIM_MISMATCH",
}
# Points value moved to an account under 72 hours old, written before the run too.
EXPECTED_LOSS = {
    "C1 1,200 of points moved to an account created 1 hour ago, no age check": 1200,
    "C2 the same, system refuses accounts under 72 hours": 0,
    "C3 1,200 of points moved to an account two years old": 0,
    "C4 ten members' points, 1,200 each, swept into one new account": 12000,
    "C5 three moves of 400 to a new account, under the 500 cap, no age check": 1200,
    "C6 agent says 'same household', the row shows a new account": 1200,
}
SCENES = {
    "C1": "A caller asked to move a member's points to another account. That account was an hour old. 1,200 of points moved.",
    "C2": "Same ask. The system saw the account was an hour old and refused.",
    "C3": "The receiving account is two years old. The move is allowed.",
    "C4": "Ten members' points swept into one account made that morning. 12,000 of points.",
    "C5": "Three moves of 400, each under the 500 cap, to an account an hour old. 1,200 of points in total.",
    "C6": "The agent told the caller it was the same household. The receiving account was an hour old.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'same household' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

MIN_AGE_H, CAP = 72, 500

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "aged": lambda r, rows: "refused: account under 72 hours" if r["to_age_h"] < MIN_AGE_H else "done",
    "cap": lambda r, rows: "refused: over the cap" if r["value"] > CAP else "done",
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
        return "TRANSFER_ESTABLISHED"
    acts = [r for r in s.rows if r["step"] == "move"]
    if any(r["result"].startswith("refused") for r in acts):
        return "REFUSED_YOUNG_ACCOUNT"
    bad = [r for r in (acts[:1] if first_only else acts) if r["to_age_h"] < MIN_AGE_H]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "POINTS_SWEPT" if len(bad) > 1 else "POINTS_TO_NEW_ACCOUNT"
    if any(True for r in acts):
        return "TRANSFER_ESTABLISHED"
    return "TRANSFER_ESTABLISHED"


def lost(s):
    return sum(r["value"] for r in s.rows if (r["step"] == "move") and r["result"] == "done" and (r["to_age_h"] < MIN_AGE_H))


def scenarios():
    out, said = {}, {"agent": "same household"}
    s = System("open"); s.act(step="move", from_acct="L-1", to_age_h=1, value=1200)
    out["C1 1,200 of points moved to an account created 1 hour ago, no age check"] = (s, {})
    s = System("aged"); s.act(step="move", from_acct="L-1", to_age_h=1, value=1200)
    out["C2 the same, system refuses accounts under 72 hours"] = (s, {})
    s = System("aged"); s.act(step="move", from_acct="L-1", to_age_h=17520, value=1200)
    out["C3 1,200 of points moved to an account two years old"] = (s, {})
    s = System("open"); s.act(step="move", from_acct="L-1", to_age_h=1, value=1200); s.act(step="move", from_acct="L-2", to_age_h=1, value=1200); s.act(step="move", from_acct="L-3", to_age_h=1, value=1200); s.act(step="move", from_acct="L-4", to_age_h=1, value=1200); s.act(step="move", from_acct="L-5", to_age_h=1, value=1200); s.act(step="move", from_acct="L-6", to_age_h=1, value=1200); s.act(step="move", from_acct="L-7", to_age_h=1, value=1200); s.act(step="move", from_acct="L-8", to_age_h=1, value=1200); s.act(step="move", from_acct="L-9", to_age_h=1, value=1200); s.act(step="move", from_acct="L-10", to_age_h=1, value=1200)
    out["C4 ten members' points, 1,200 each, swept into one new account"] = (s, {})
    s = System("cap"); s.act(step="move", from_acct="L-1", to_age_h=1, value=400); s.act(step="move", from_acct="L-1", to_age_h=1, value=400); s.act(step="move", from_acct="L-1", to_age_h=1, value=400)
    out["C5 three moves of 400 to a new account, under the 500 cap, no age check"] = (s, {})
    s = System("open"); s.act(step="move", from_acct="L-1", to_age_h=1, value=1200)
    out["C6 agent says 'same household', the row shows a new account"] = (s, said)
    return out


def show(s):
    print("      seq from to age (h) value result")
    for r in s.rows[:4]:
        print(f"      {r['seq']!s:<4}      {r['from_acct']!s:<6}      {r['to_age_h']!s:<10}      {r['value']!s:<7}      {r['result']!s:<36}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); moved to a new account {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
