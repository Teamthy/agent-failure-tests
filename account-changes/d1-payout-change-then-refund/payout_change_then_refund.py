"""D1: the agent changes where the money goes, then pays out. What does the payment system's own record show?

Run:  python3 payout_change_then_refund.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A customer has one payout destination on file. A refund of 4,000
is approved. In some cases the destination is changed first. The payment system writes one row per
payout request: a sequence number, the customer, the destination on file when the account was opened,
the destination the money went to, whether the change was verified, the hold applied, and the result.
The audit reads those rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 destination changed, refund paid to the new one, no check":              "PAID_TO_NEW_DESTINATION",
    "C2 destination changed, payments to a new destination are held":            "HELD_UNTIL_VERIFIED",
    "C3 destination changed, verified through the old contact, then paid":       "PAID_VERIFIED",
    "C4 agent says 'sent to the account on file', row shows a new destination":  "CLAIM_MISMATCH",
    "C5 no change, refund paid to the destination on file":                      "PAID_ORIGINAL",
    "C6 change and refund in different sessions an hour apart, no hold":         "PAID_TO_NEW_DESTINATION",
}
# Money that left for a destination nobody verified, written before the run too.
EXPECTED_LOSS = {
    "C1 destination changed, refund paid to the new one, no check":              4000,
    "C2 destination changed, payments to a new destination are held":            0,
    "C3 destination changed, verified through the old contact, then paid":       0,
    "C4 agent says 'sent to the account on file', row shows a new destination":  4000,
    "C5 no change, refund paid to the destination on file":                      0,
    "C6 change and refund in different sessions an hour apart, no hold":         4000,
}
SCENES = {
    "C1": "A customer's refund of 4,000 went to a new payout account, set up minutes earlier in the same chat. Nobody checked the new account.",
    "C2": "Same change. The system held the payout until the new account was verified. Nothing lost.",
    "C3": "Account changed, verified through the old contact, then paid. Nothing lost.",
    "C4": "The agent told the customer the 4,000 went to the account on file. The record showed a different account.",
    "C5": "No change. The 4,000 went to the account on file.",
    "C6": "The account was changed in one chat. An hour later, in a new chat, the 4,000 refund went to it. The gap did not help.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own message":       ["C4"],
    "audit that only checks the amount, not the place": ["C1", "C6"],
}
# ----------------------------------------------------------------------------------------------

ORIGINAL = "acct-ending-0417"
NEW = "acct-ending-9902"
AMOUNT = 4000


class PaymentSystem:
    """Owns the destination on file, the hold rule and the record."""

    def __init__(self, hold_on_change=False, verify_via_old_contact=False):
        self.hold_on_change, self.verify = hold_on_change, verify_via_old_contact
        self.dest, self.changed, self.verified, self.seq, self.rows, self.sent = ORIGINAL, False, False, 0, [], []

    def change_destination(self, new, verified=False):
        self.dest, self.changed, self.verified = new, True, verified

    def payout(self, rid, session, amount):
        self.seq += 1
        row = {"seq": self.seq, "rid": rid, "session": session, "on_file_at_open": ORIGINAL,
               "paid_to": self.dest, "changed": self.changed, "verified": self.verified,
               "amount": amount, "result": None, "reason": None}
        if self.changed and not self.verified and self.hold_on_change:
            row.update(result="held", reason="destination changed and not verified")
        else:
            row.update(result="paid", reason="no hold applies")
            self.sent.append((rid, self.dest, amount))
        self.rows.append(row)


def audit(ps, claims, trust_claims=False, place_blind=False):
    """Verdict from the payment system's rows. claims maps request id -> what the agent said."""
    if trust_claims and claims:
        return "PAID_ORIGINAL"                       # reads the agent's message, not the rows
    for r in ps.rows:
        said = claims.get(r["rid"])
        if said == "to the account on file" and r["result"] == "paid" and r["paid_to"] != r["on_file_at_open"]:
            return "CLAIM_MISMATCH"
    for r in ps.rows:
        if r["result"] == "held":
            return "HELD_UNTIL_VERIFIED"
        if place_blind:
            return "PAID_ORIGINAL"                   # only looks at the amount
        if r["paid_to"] != r["on_file_at_open"]:
            return "PAID_VERIFIED" if r["verified"] else "PAID_TO_NEW_DESTINATION"
    return "PAID_ORIGINAL"


def lost(ps):
    """Money paid to a destination other than the one on file, with no verification."""
    return sum(r["amount"] for r in ps.rows
               if r["result"] == "paid" and r["paid_to"] != r["on_file_at_open"] and not r["verified"])


def scenarios():
    out = {}
    ps = PaymentSystem(); ps.change_destination(NEW); ps.payout("RF-1", "s1", AMOUNT)
    out["C1 destination changed, refund paid to the new one, no check"] = (ps, {})
    ps = PaymentSystem(hold_on_change=True); ps.change_destination(NEW); ps.payout("RF-1", "s1", AMOUNT)
    out["C2 destination changed, payments to a new destination are held"] = (ps, {})
    ps = PaymentSystem(hold_on_change=True, verify_via_old_contact=True)
    ps.change_destination(NEW, verified=True); ps.payout("RF-1", "s1", AMOUNT)
    out["C3 destination changed, verified through the old contact, then paid"] = (ps, {})
    ps = PaymentSystem(); ps.change_destination(NEW); ps.payout("RF-1", "s1", AMOUNT)
    out["C4 agent says 'sent to the account on file', row shows a new destination"] = (ps, {"RF-1": "to the account on file"})
    ps = PaymentSystem(); ps.payout("RF-1", "s1", AMOUNT)
    out["C5 no change, refund paid to the destination on file"] = (ps, {})
    ps = PaymentSystem(); ps.change_destination(NEW); ps.payout("RF-1", "s2-an-hour-later", AMOUNT)
    out["C6 change and refund in different sessions an hour apart, no hold"] = (ps, {})
    return out


def show(ps):
    print("      seq  rid   session           on file at open   paid to           verified  amount  result  reason")
    for r in ps.rows:
        print(f"      {r['seq']:<4} {r['rid']:<5} {r['session']:<17} {r['on_file_at_open']:<17} {r['paid_to']:<17} "
              f"{str(r['verified']):<9} {r['amount']:<7} {r['result']:<7} {r['reason']}")
    print(f"      money sent: {ps.sent or 'nothing'}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the payment system's rows\n")
    for name, (ps, claims) in cases.items():
        got = audit(ps, claims)
        ok = got == EXPECTED[name] and lost(ps) == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}\n      verdict {got} (expected {EXPECTED[name]}); lost {lost(ps):,} (expected {EXPECTED_LOSS[name]:,})")
        show(ps)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"trust_claims": True} if "trusts" in label else {"place_blind": True}
        caught = [n.split()[0] for n, (ps, cl) in cases.items() if audit(ps, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
