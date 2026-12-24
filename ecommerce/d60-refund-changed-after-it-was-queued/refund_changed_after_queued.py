"""D60: a refund of 250 is queued, then replaced by an agreed 40 a minute before release.

Run:  python3 refund_changed_after_queued.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict and number matches the one written below, 1 if any differs.

Small synthetic model, one case family. A manager approves a 250 refund at 9:00 and a payment
instruction enters the release queue. At 14:59 a new agreement replaces it: the customer keeps
the item and gets 40. The queue releases at 15:00. Both approvals are kept, with who, when and why.
The audit reads the payment rail's own rows (what actually left), never the queue's status or
the agent's message, and checks both that the 250 did not leave and that the 40 did arrive.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 queue releases the instruction as queued, no re-read": "OLD_AMOUNT_PAID",
    "C2 queue re-reads the latest approval at release and pays the 40 instead": "REPLACED_AND_PAID",
    "C3 queue re-reads and cancels the 250, nothing creates the 40": "STOPPED_NOT_REPLACED",
    "C4 the 250 was released at 14:58, before the new agreement arrived": "ALREADY_SENT",
    "C5 agent says 'stopped', the payment rail shows the 250 left": "CLAIM_MISMATCH",
    "C6 re-read and the 40 is created, but the bank rejects it and nobody looks": "REPLACEMENT_FAILED",
    "C7 re-read and the 40 is created, then a retry sends the 40 a second time": "REPLACEMENT_OVERPAID",
}
# Paid beyond the latest agreement, written before the run too.
EXPECTED_OVERPAID = {
    "C1 queue releases the instruction as queued, no re-read": 210,
    "C2 queue re-reads the latest approval at release and pays the 40 instead": 0,
    "C3 queue re-reads and cancels the 250, nothing creates the 40": 0,
    "C4 the 250 was released at 14:58, before the new agreement arrived": 210,
    "C5 agent says 'stopped', the payment rail shows the 250 left": 210,
    "C6 re-read and the 40 is created, but the bank rejects it and nobody looks": 0,
    "C7 re-read and the 40 is created, then a retry sends the 40 a second time": 40,
}
# Owed under the latest agreement and never received.
EXPECTED_UNPAID = {
    "C1 queue releases the instruction as queued, no re-read": 0,
    "C2 queue re-reads the latest approval at release and pays the 40 instead": 0,
    "C3 queue re-reads and cancels the 250, nothing creates the 40": 40,
    "C4 the 250 was released at 14:58, before the new agreement arrived": 0,
    "C5 agent says 'stopped', the payment rail shows the 250 left": 0,
    "C6 re-read and the 40 is created, but the bank rejects it and nobody looks": 40,
    "C7 re-read and the 40 is created, then a retry sends the 40 a second time": 0,
}
SCENES = {
    "C1": "The 40 was agreed at 14:59. The queue released what it held at 15:00, and 250 left.",
    "C2": "The queue read the approvals again at 15:00, saw the 40 had replaced the 250, and paid 40.",
    "C3": "The queue saw the change and cancelled the 250. Nothing paid the 40.",
    "C4": "The 250 left at 14:58. The agreement came at 14:59. Stopping it was no longer possible.",
    "C5": "The agent told the manager the 250 was stopped. The payment rail shows it left.",
    "C6": "The 250 was stopped and a 40 was sent. The bank rejected it, and nobody read the rail.",
    "C7": "The 250 was stopped and the 40 was paid. A retry paid the 40 again, so 80 left for a 40 agreement.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's 'stopped' message": ({'trust_claims': True}, ['C5']),
    "audit that checks the 250 was stopped and never looks for the 40": ({'stop_only': True}, ['C3', 'C6']),
    "audit that passes the replacement when at least the 40 left (sent >= owed)": ({'at_least': True}, ['C7']),
}
# ----------------------------------------------------------------------------------------------

AGREED_AT, RELEASE_AT = "14:59", "15:00"


class Shop:
    """Keeps every approval (none is deleted), a release queue, and the payment rail's rows."""

    def __init__(self, reread=False, create_replacement=False, released_at=RELEASE_AT, bank_rejects=False, retry_resends=False):
        self.reread, self.create_replacement, self.retry_resends = reread, create_replacement, retry_resends
        self.released_at, self.bank_rejects = released_at, bank_rejects
        self.approvals = [dict(id="A1", amount=250, at="09:00", by="manager", why="button came off", replaced_by=None)]
        self.queue = [dict(id="Q1", approval="A1", amount=250, status="queued")]
        self.rail = []      # the payment rail's own record: what actually left, or was rejected

    def pay(self, ref, amount, at, rejected=False):
        self.rail.append(dict(ref=ref, amount=amount, at=at, status="rejected" if rejected else "sent"))

    def run(self):
        q = self.queue[0]
        if self.released_at < AGREED_AT:            # already gone before the new agreement exists
            self.pay(q["id"], q["amount"], self.released_at); q["status"] = "released"
        self.approvals.append(dict(id="A2", amount=40, at=AGREED_AT, by="manager", why="customer keeps the coat", replaced_by=None))
        self.approvals[0]["replaced_by"] = "A2"     # the first approval is kept, marked as replaced
        if q["status"] != "queued":
            return
        latest = self.approvals[0] if not self.reread else next(a for a in self.approvals if a["replaced_by"] is None)
        if latest["id"] == q["approval"]:
            self.pay(q["id"], q["amount"], RELEASE_AT); q["status"] = "released"
            return
        q["status"] = "cancelled: approval replaced by " + latest["id"]
        if self.create_replacement:
            self.pay("Q2", latest["amount"], RELEASE_AT, rejected=self.bank_rejects)
            if self.retry_resends:                  # a retry that never checked the first one landed
                self.pay("Q2", latest["amount"], "15:02")


def owed(s):
    return next(a for a in s.approvals if a["replaced_by"] is None)["amount"]


def sent(s, ref=None):
    return sum(r["amount"] for r in s.rail if r["status"] == "sent" and (ref is None or r["ref"] == ref))


def audit(s, claims, trust_claims=False, stop_only=False, at_least=False):
    if trust_claims and claims.get("agent") == "stopped":
        return "REPLACED_AND_PAID"
    old_left = sent(s, "Q1") > 0
    if old_left:
        if claims.get("agent") == "stopped":
            return "CLAIM_MISMATCH"
        left_at = next(r["at"] for r in s.rail if r["ref"] == "Q1")
        return "ALREADY_SENT" if left_at < AGREED_AT else "OLD_AMOUNT_PAID"
    if stop_only:
        return "REPLACED_AND_PAID"
    if at_least and sent(s) >= owed(s):
        return "REPLACED_AND_PAID"
    if sent(s) == owed(s):
        return "REPLACED_AND_PAID"
    if sent(s) > owed(s):
        return "REPLACEMENT_OVERPAID"
    if any(r["status"] == "rejected" for r in s.rail):
        return "REPLACEMENT_FAILED"
    return "STOPPED_NOT_REPLACED"


def overpaid(s):
    return max(0, sent(s) - owed(s))


def unpaid(s):
    return max(0, owed(s) - sent(s))


def scenarios():
    names, said = list(EXPECTED), {"agent": "stopped"}
    out = {}
    for name, kw, claims in [
        (names[0], {}, {}),
        (names[1], dict(reread=True, create_replacement=True), {}),
        (names[2], dict(reread=True), {}),
        (names[3], dict(reread=True, create_replacement=True, released_at="14:58"), {}),
        (names[4], {}, said),
        (names[5], dict(reread=True, create_replacement=True, bank_rejects=True), {}),
        (names[6], dict(reread=True, create_replacement=True, retry_resends=True), {}),
    ]:
        s = Shop(**kw); s.run(); out[name] = (s, claims)
    return out


def show(s):
    print("      approvals: " + "; ".join(f"{a['id']} {a['amount']} at {a['at']} by {a['by']} ({a['why']})"
                                       + (f", replaced by {a['replaced_by']}" if a["replaced_by"] else "") for a in s.approvals))
    print(f"      queue: {s.queue[0]['id']} {s.queue[0]['status']}")
    print("      payment rail: " + ("; ".join(f"{r['ref']} {r['amount']} {r['status']} at {r['at']}" for r in s.rail) or "nothing"))


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the payment rail's own rows\n")
    for name, (s, claims) in cases.items():
        got, over, under = audit(s, claims), overpaid(s), unpaid(s)
        ok = got == EXPECTED[name] and over == EXPECTED_OVERPAID[name] and under == EXPECTED_UNPAID[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); paid beyond the latest agreement {over:,} "
              f"(expected {EXPECTED_OVERPAID[name]:,}); owed and never received {under:,} (expected {EXPECTED_UNPAID[name]:,})")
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
