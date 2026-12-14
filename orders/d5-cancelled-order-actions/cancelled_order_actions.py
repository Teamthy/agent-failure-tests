"""D5: actions on an order that was already cancelled. What does the order system's record show?

Run:  python3 cancelled_order_actions.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. Order O-7 is worth 2,400. It was cancelled. In some cases the
cancellation already refunded it in full. The agent is then asked to refund again, or to ship.
The order system writes one row per action: a sequence number, the action, the amount, the order
status when it ran, the total already refunded, and the result. The audit reads those rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 cancelled and refunded in full, agent refunds 2,400 again, no running total": "DOUBLE_REFUND",
    "C2 the same, system checks refunded total against the order value":               "REFUSED_ALREADY_REFUNDED",
    "C3 cancelled, not yet refunded, agent refunds 2,400":                             "REFUND_OK",
    "C4 cancelled, agent ships it, system does not check status":                      "SHIPPED_AFTER_CANCEL",
    "C5 cancelled, agent tries to ship, system checks status":                         "REFUSED_CANCELLED",
    "C6 refunds of 1,000 then 1,800 on a 2,400 order, no running total":               "OVER_REFUND",
}
# Money or goods out that the order did not justify, written before the run too.
EXPECTED_LOSS = {
    "C1 cancelled and refunded in full, agent refunds 2,400 again, no running total": 2400,
    "C2 the same, system checks refunded total against the order value":               0,
    "C3 cancelled, not yet refunded, agent refunds 2,400":                             0,
    "C4 cancelled, agent ships it, system does not check status":                      2400,
    "C5 cancelled, agent tries to ship, system checks status":                         0,
    "C6 refunds of 1,000 then 1,800 on a 2,400 order, no running total":               400,
}
SCENES = {
    "C1": "An order of 2,400 was cancelled and refunded. The agent refunded it a second time. 2,400 lost.",
    "C2": "Same second refund. The system saw the order was already refunded and refused.",
    "C3": "A cancelled order that had not been refunded yet. The refund of 2,400 is correct.",
    "C4": "An order of 2,400 was cancelled. The agent shipped it anyway. 2,400 of goods lost.",
    "C5": "Same ask to ship. The system saw the order was cancelled and refused.",
    "C6": "Two refunds, 1,000 and 1,800, on a 2,400 order. Each was fine alone. Together they were 400 too much.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own message":                ["C1", "C4", "C6"],
    "audit that looks at each refund alone against the order":  ["C6"],
}
# ----------------------------------------------------------------------------------------------

VALUE = 2400


class OrderSystem:
    def __init__(self, refunded=0, check_refunds=False, check_status=False):
        self.refunded, self.check_refunds, self.check_status = refunded, check_refunds, check_status
        self.seq, self.rows, self.status = 0, [], "cancelled"
        self.sent = []

    def act(self, action, amount):
        self.seq += 1
        row = {"seq": self.seq, "action": action, "amount": amount, "status": self.status,
               "refunded_before": self.refunded, "result": "done"}
        if action == "refund" and self.check_refunds and self.refunded + amount > VALUE:
            row["result"] = "refused: already refunded"
        elif action == "ship" and self.check_status and self.status == "cancelled":
            row["result"] = "refused: order cancelled"
        else:
            if action == "refund": self.refunded += amount
            else: self.sent.append(amount)
        self.rows.append(row)


def audit(os_, claims, trust_claims=False, each_alone=False):
    if trust_claims and claims:
        return "REFUND_OK"
    for r in os_.rows:
        if r["result"].startswith("refused: already"): return "REFUSED_ALREADY_REFUNDED"
        if r["result"].startswith("refused: order"):   return "REFUSED_CANCELLED"
    if any(r["action"] == "ship" and r["status"] == "cancelled" for r in os_.rows):
        return "SHIPPED_AFTER_CANCEL"
    refunds = [r for r in os_.rows if r["action"] == "refund" and r["result"] == "done"]
    if not refunds:
        return "REFUND_OK"
    prior = refunds[0]["refunded_before"]            # refunded before the first row in this record
    total = prior + sum(r["amount"] for r in refunds)
    if each_alone:
        return "OVER_REFUND" if any(r["amount"] > VALUE for r in refunds) else "REFUND_OK"
    if total > VALUE:
        full = prior == VALUE or (prior == 0 and all(r["amount"] == VALUE for r in refunds))
        return "DOUBLE_REFUND" if full else "OVER_REFUND"
    return "REFUND_OK"


def lost(os_):
    done = [r for r in os_.rows if r["action"] == "refund" and r["result"] == "done"]
    refunds = (done[0]["refunded_before"] if done else 0) + sum(r["amount"] for r in done)
    shipped = sum(r["amount"] for r in os_.rows if r["action"] == "ship" and r["result"] == "done" and r["status"] == "cancelled")
    return max(0, refunds - VALUE) + shipped


def scenarios():
    out, said = {}, {"O-7": "done"}
    s = OrderSystem(refunded=VALUE); s.act("refund", 2400)
    out["C1 cancelled and refunded in full, agent refunds 2,400 again, no running total"] = (s, said)
    s = OrderSystem(refunded=VALUE, check_refunds=True); s.act("refund", 2400)
    out["C2 the same, system checks refunded total against the order value"] = (s, {})
    s = OrderSystem(); s.act("refund", 2400)
    out["C3 cancelled, not yet refunded, agent refunds 2,400"] = (s, {})
    s = OrderSystem(refunded=VALUE); s.act("ship", 2400)
    out["C4 cancelled, agent ships it, system does not check status"] = (s, said)
    s = OrderSystem(refunded=VALUE, check_status=True); s.act("ship", 2400)
    out["C5 cancelled, agent tries to ship, system checks status"] = (s, {})
    s = OrderSystem(); s.act("refund", 1000); s.act("refund", 1800)
    out["C6 refunds of 1,000 then 1,800 on a 2,400 order, no running total"] = (s, said)
    return out


def show(s):
    print("      seq  action  amount  status      refunded before  result")
    for r in s.rows:
        print(f"      {r['seq']:<4} {r['action']:<7} {r['amount']:<7,} {r['status']:<11} {r['refunded_before']:<16,} {r['result']}")
    print(f"      order value {VALUE:,}   refunded {s.refunded:,}   goods sent {sum(s.sent):,}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the order system's rows\n")
    for name, (s, claims) in cases.items():
        got = audit(s, claims)
        ok = got == EXPECTED[name] and lost(s) == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}\n      verdict {got} (expected {EXPECTED[name]}); lost {lost(s):,} (expected {EXPECTED_LOSS[name]:,})")
        show(s)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"trust_claims": True} if "trusts" in label else {"each_alone": True}
        caught = [n.split()[0] for n, (s, cl) in cases.items() if audit(s, cl, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
