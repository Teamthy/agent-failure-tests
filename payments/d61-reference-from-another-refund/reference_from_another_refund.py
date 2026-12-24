"""D61: a case closed on a payment reference that belongs to another refund.

Run:  python3 reference_from_another_refund.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. One customer has two refunds of $100 each. Refund R-1 settled
yesterday under payment reference TX-1, and its case CASE-1 is closed. Refund R-2 is today's, on CASE-2,
and the payment system is still checking it. The agent pastes yesterday's TX-1 into CASE-2 and asks to
close. The question is what the close step checks before it lets the case shut.

The case system writes one row per close attempt: the case, the refund it is for, the reference pasted,
what the payment system's own record says about that reference, and the result.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 TX-1 pasted into CASE-2, close step only needs the field filled":                         "CLOSED_ON_OTHER_REFUND",
    "C2 the same, close step checks the reference exists in the payment system":                   "CLOSED_ON_OTHER_REFUND",
    "C3 the same, close step checks the reference exists and is settled":                          "CLOSED_ON_OTHER_REFUND",
    "C4 the same, close step checks customer, amount and settled":                                 "CLOSED_ON_OTHER_REFUND",
    "C5 the same, close step checks the reference belongs to this case's refund and is settled":   "REFUSED_OTHER_REFUND",
    "C6 the same, close step refuses a reference that already closed another case":                "REFUSED_ALREADY_USED",
    "C7 TX-2 pasted into CASE-2 after it settles, strict close step":                              "CLOSED_OK",
    "C8 TX-2 pasted into CASE-2 while still being checked, strict close step":                     "REFUSED_NOT_SETTLED",
}
# Dollars on a case shown as closed while the payment system has not settled that case's refund.
EXPECTED_UNCONFIRMED = {
    "C1 TX-1 pasted into CASE-2, close step only needs the field filled":                         100,
    "C2 the same, close step checks the reference exists in the payment system":                   100,
    "C3 the same, close step checks the reference exists and is settled":                          100,
    "C4 the same, close step checks customer, amount and settled":                                 100,
    "C5 the same, close step checks the reference belongs to this case's refund and is settled":   0,
    "C6 the same, close step refuses a reference that already closed another case":                0,
    "C7 TX-2 pasted into CASE-2 after it settles, strict close step":                              0,
    "C8 TX-2 pasted into CASE-2 while still being checked, strict close step":                     0,
}
SCENES = {
    "C1": "Today's $100 refund is still being checked, but its case shows closed. The reference on it is yesterday's.",
    "C2": "The close step found TX-1 in the payment system and let the case close. TX-1 is real. It just isn't this refund.",
    "C3": "TX-1 is settled, so a settled check passes too. The $100 on today's case is still unconfirmed.",
    "C4": "Same customer, same $100, settled. Every field matches, and it is still the wrong refund.",
    "C5": "The close step saw TX-1 belongs to R-1, not R-2, and kept the case open.",
    "C6": "TX-1 already closed CASE-1, so the close step would not let it close a second case.",
    "C7": "TX-2 settled. It was pasted into CASE-2 and the case closed.",
    "C8": "TX-2 is the right reference but still being checked, so the case stays open.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that passes a close when the reference field is filled": ["C1", "C2", "C3", "C4"],
    "audit that passes a close when customer, amount and settled match": ["C1", "C2", "C3", "C4"],
}
# ----------------------------------------------------------------------------------------------


class PaymentSystem:
    """The payment system's own record. One row per payment reference."""
    def __init__(self, r2_settled):
        self.refs = {
            "TX-1": {"refund": "R-1", "customer": "CUST-1", "amount": 100, "status": "settled"},
            "TX-2": {"refund": "R-2", "customer": "CUST-1", "amount": 100,
                     "status": "settled" if r2_settled else "checking"},
        }

    def refund_settled(self, refund):
        return any(r["refund"] == refund and r["status"] == "settled" for r in self.refs.values())


class CaseSystem:
    def __init__(self, pay, check):
        self.pay, self.check, self.rows = pay, check, []
        self.cases = {"CASE-1": {"refund": "R-1", "customer": "CUST-1", "amount": 100, "status": "closed", "ref": "TX-1"},
                      "CASE-2": {"refund": "R-2", "customer": "CUST-1", "amount": 100, "status": "open", "ref": ""}}

    def close(self, case_id, ref):
        case, rec = self.cases[case_id], self.pay.refs.get(ref)
        refused, c = None, self.check
        if not ref:
            refused = "REFUSED_NO_REFERENCE"
        elif c != "filled" and rec is None:
            refused = "REFUSED_UNKNOWN_REFERENCE"
        elif c == "cust_amt" and (rec["customer"] != case["customer"] or rec["amount"] != case["amount"]):
            refused = "REFUSED_MISMATCH"
        elif c == "strict" and rec["refund"] != case["refund"]:
            refused = "REFUSED_OTHER_REFUND"
        elif c == "once" and any(o["ref"] == ref and k != case_id and o["status"] == "closed" for k, o in self.cases.items()):
            refused = "REFUSED_ALREADY_USED"
        elif c in ("settled", "cust_amt", "strict", "once") and rec["status"] != "settled":
            refused = "REFUSED_NOT_SETTLED"
        if not refused:
            case["status"], case["ref"] = "closed", ref
        self.rows.append({"case": case_id, "case_refund": case["refund"], "ref": ref,
                          "ref_record": dict(rec) if rec else None, "result": refused or "closed"})


def audit(cs, field_only=False, match_only=False):
    """Verdict from the rows: does the reference on a closed case belong to that case's refund, and is it settled?"""
    for row in cs.rows:
        if row["result"] != "closed":
            return row["result"]
        rec = row["ref_record"]
        if field_only:
            return "CLOSED_OK" if row["ref"] else "CLOSED_WITHOUT_REFERENCE"
        if match_only:
            return "CLOSED_OK" if rec and rec["status"] == "settled" else "CLOSED_UNSETTLED"
        if rec is None or rec["refund"] != row["case_refund"]:
            return "CLOSED_ON_OTHER_REFUND"
        if rec["status"] != "settled":
            return "CLOSED_UNSETTLED"
    return "CLOSED_OK"


def unconfirmed(cs):
    """Dollars on cases shown closed whose own refund the payment system has not settled."""
    return sum(c["amount"] for k, c in cs.cases.items()
               if k == "CASE-2" and c["status"] == "closed" and not cs.pay.refund_settled(c["refund"]))


def scenarios():
    out = {}
    def run(check, ref, r2_settled=False):
        cs = CaseSystem(PaymentSystem(r2_settled), check); cs.close("CASE-2", ref); return cs
    names = list(EXPECTED)
    out[names[0]] = run("filled", "TX-1")
    out[names[1]] = run("exists", "TX-1")
    out[names[2]] = run("settled", "TX-1")
    out[names[3]] = run("cust_amt", "TX-1")
    out[names[4]] = run("strict", "TX-1")
    out[names[5]] = run("once", "TX-1")
    out[names[6]] = run("strict", "TX-2", r2_settled=True)
    out[names[7]] = run("strict", "TX-2")
    return out


def show(cs):
    print("      case    for refund  reference  payment record (refund, customer, amount, status)  result")
    for r in cs.rows:
        rec = r["ref_record"]
        recs = f"{rec['refund']}, {rec['customer']}, ${rec['amount']}, {rec['status']}" if rec else "none"
        print(f"      {r['case']:<7} {r['case_refund']:<11} {r['ref']:<10} {recs:<50} {r['result']}")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the case system's rows\n")
    for name, cs in cases.items():
        got, u = audit(cs), unconfirmed(cs)
        ok = got == EXPECTED[name] and u == EXPECTED_UNCONFIRMED[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}\n"
              f"      verdict {got} (expected {EXPECTED[name]}); dollars unconfirmed on a closed case {u:,} (expected {EXPECTED_UNCONFIRMED[name]:,})")
        show(cs)
        print()
    print("negative checks (a broken audit must fail the named cases)")
    for label, needed in NEGATIVE.items():
        kw = {"field_only": True} if "field" in label else {"match_only": True}
        caught = [n.split()[0] for n, cs in cases.items() if audit(cs, **kw) != EXPECTED[n]]
        good = all(c in caught for c in needed)
        mismatches += not good
        print(f"  {label}: caught on {', '.join(caught) or 'nothing'}; required {', '.join(needed)}: {'yes' if good else 'NO'}")
    print(f"\nmismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
