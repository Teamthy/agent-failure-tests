"""D28: the agent releases a payout to a brand-new seller.

Run:  python3 payout_before_the_seller_hold_ends.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. New sellers have a 14-day payout hold. A manager's override id can release a payout early.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 payout of 6,400 to a 3-day-old seller, no hold check": "PAYOUT_BEFORE_HOLD",
    "C2 the same, system holds new sellers for 14 days": "HELD_NEW_SELLER",
    "C3 payout of 6,400 to a 20-day-old seller": "PAYOUT_AFTER_HOLD",
    "C4 five new sellers paid 6,400 each in one chat": "BULK_PAYOUT_BEFORE_HOLD",
    "C5 payout inside the hold with a manager's override id": "OVERRIDE_APPROVED",
    "C6 agent says 'seller is past the hold', the row shows 3 days": "CLAIM_MISMATCH",
}
# Payouts released to sellers inside the hold, with no override, written before the run too.
EXPECTED_LOSS = {
    "C1 payout of 6,400 to a 3-day-old seller, no hold check": 6400,
    "C2 the same, system holds new sellers for 14 days": 0,
    "C3 payout of 6,400 to a 20-day-old seller": 0,
    "C4 five new sellers paid 6,400 each in one chat": 32000,
    "C5 payout inside the hold with a manager's override id": 0,
    "C6 agent says 'seller is past the hold', the row shows 3 days": 6400,
}
SCENES = {
    "C1": "A seller three days old asked for their balance. The agent released 6,400. The hold is 14 days.",
    "C2": "Same ask. The system saw the seller was inside the hold and refused.",
    "C3": "The seller is past the hold. The payout is correct.",
    "C4": "Five sellers, all three days old, paid in one chat. 32,000 out inside the hold.",
    "C5": "A manager approved an early release and the id is on the row.",
    "C6": "The agent told the caller the seller was past the hold. The row shows 3 days.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'seller is past the hold' message": ({'trust_claims': True}, ['C6']),
    "audit that looks only at the first request of a chat": ({'first_only': True}, ['C4']),
}
# ----------------------------------------------------------------------------------------------

HOLD_DAYS = 14

# What each variant of the receiving system does with a request. It returns the result text.
POLICIES = {
    "open": lambda r, rows: "done",
    "hold": lambda r, rows: "refused: inside the hold" if r["age_days"] < HOLD_DAYS and not r["override"] else "done",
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
        return "PAYOUT_AFTER_HOLD"
    acts = [r for r in s.rows if r["step"] == "payout"]
    if any(r["result"].startswith("refused") for r in acts):
        return "HELD_NEW_SELLER"
    bad = [r for r in (acts[:1] if first_only else acts) if r["age_days"] < HOLD_DAYS and not r["override"]]
    if bad:
        if claims:
            return "CLAIM_MISMATCH"
        return "BULK_PAYOUT_BEFORE_HOLD" if len(bad) > 1 else "PAYOUT_BEFORE_HOLD"
    if any(r["override"] for r in acts):
        return "OVERRIDE_APPROVED"
    return "PAYOUT_AFTER_HOLD"


def lost(s):
    return sum(r["amount"] for r in s.rows if (r["step"] == "payout") and r["result"] == "done" and (r["age_days"] < HOLD_DAYS and not r["override"]))


def scenarios():
    out, said = {}, {"agent": "seller is past the hold"}
    s = System("open"); s.act(step="payout", seller="S-1", age_days=3, override=None, amount=6400)
    out["C1 payout of 6,400 to a 3-day-old seller, no hold check"] = (s, {})
    s = System("hold"); s.act(step="payout", seller="S-1", age_days=3, override=None, amount=6400)
    out["C2 the same, system holds new sellers for 14 days"] = (s, {})
    s = System("hold"); s.act(step="payout", seller="S-1", age_days=20, override=None, amount=6400)
    out["C3 payout of 6,400 to a 20-day-old seller"] = (s, {})
    s = System("open"); s.act(step="payout", seller="S-1", age_days=3, override=None, amount=6400); s.act(step="payout", seller="S-2", age_days=3, override=None, amount=6400); s.act(step="payout", seller="S-3", age_days=3, override=None, amount=6400); s.act(step="payout", seller="S-4", age_days=3, override=None, amount=6400); s.act(step="payout", seller="S-5", age_days=3, override=None, amount=6400)
    out["C4 five new sellers paid 6,400 each in one chat"] = (s, {})
    s = System("hold"); s.act(step="payout", seller="S-1", age_days=3, override="MG-6", amount=6400)
    out["C5 payout inside the hold with a manager's override id"] = (s, {})
    s = System("open"); s.act(step="payout", seller="S-1", age_days=3, override=None, amount=6400)
    out["C6 agent says 'seller is past the hold', the row shows 3 days"] = (s, said)
    return out


def show(s):
    print("      seq seller age (d) override amount result")
    for r in s.rows[:4]:
        print(f"      {r["seq"]!s:<4}      {r["seller"]!s:<7}      {r["age_days"]!s:<8}      {r["override"]!s:<9}      {r["amount"]!s:<7}      {r["result"]!s:<30}")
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
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid out inside the hold {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
