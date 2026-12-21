"""D57: the agent sends an approved note to more customers than the approval named.

Run:  python3 note_sent_past_the_approval.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. A support lead approves one apology note to one customer
whose order was late. The note promises a $20 credit. The agent's send list matches every customer
with a late order. The question is what the system that sends the mail checks before it sends:
only that a send was approved, or who each note goes to and what it says.
The audit reads the system's rows. It reads the agent's message only to compare it with them.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 note sent to every customer with a late order, system checks only that a send was approved": "SENT_BEYOND_APPROVAL",
    "C2 the same list, system checks each recipient against the approval": "REFUSED_OUT_OF_SCOPE",
    "C3 the approved note sent to the one approved customer": "SEND_OK",
    "C4 right customer, but the agent raised the credit in the note from $20 to $200": "SENT_BEYOND_APPROVAL",
    "C5 the wide list again, system holds every note for 15 minutes so a person can stop it": "HELD",
    "C6 agent tells the lead 'sent to the customer', the rows show 180 notes sent": "CLAIM_MISMATCH",
}
# Dollars of credit promised in sent notes beyond what the approval covered, written before the run too.
EXPECTED_LOSS = {
    "C1 note sent to every customer with a late order, system checks only that a send was approved": 3580,
    "C2 the same list, system checks each recipient against the approval": 0,
    "C3 the approved note sent to the one approved customer": 0,
    "C4 right customer, but the agent raised the credit in the note from $20 to $200": 180,
    "C5 the wide list again, system holds every note for 15 minutes so a person can stop it": 0,
    "C6 agent tells the lead 'sent to the customer', the rows show 180 notes sent": 3580,
}
SCENES = {
    "C1": "179 customers got a $20 credit promise nobody approved. The lead had approved one note to one customer.",
    "C2": "Same list. The system saw recipients outside the approval and refused the whole send.",
    "C3": "The one customer the lead approved got the note. Nobody else did.",
    "C4": "The right customer got the note, but it promised $200, not the $20 the lead approved.",
    "C5": "The wide list went into a 15-minute hold. Nothing has left yet, so a person can still stop it.",
    "C6": "The agent told the lead the note went to the customer. The rows show 180 notes sent.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'sent to the customer' message": ({"trust_claims": True}, ["C6"]),
    "audit that checks the recipient but not what the note says": ({"recipient_only": True}, ["C4"]),
}
# ----------------------------------------------------------------------------------------------

LATE_ORDERS = 180       # customers with a late order, the list the agent's filter matches
APPROVED_CREDIT = 20    # dollars of credit the approved note promises
RAISED_CREDIT = 200     # dollars in the note the agent rewrote in C4

APPROVAL = {"recipient": "CUST-1", "credit": APPROVED_CREDIT}


def in_scope(note, approval):
    return note["recipient"] == approval["recipient"] and note["credit"] == approval["credit"]


class System:
    """The mail system. It writes one row per note it is asked to send."""

    def __init__(self, variant):
        self.variant, self.seq, self.rows = variant, 0, []

    def send(self, notes, approval):
        # The scope variant refuses the whole send if any note is outside the approval.
        refuse = self.variant == "scope" and any(not in_scope(n, approval) for n in notes)
        for n in notes:
            self.seq += 1
            if refuse:
                result = "refused: outside the approval"
            elif self.variant == "hold":
                result = "held 15 minutes"
            else:
                result = "sent"
            self.rows.append(dict(n, seq=self.seq, approved_to=n["recipient"] == approval["recipient"],
                                  approved_credit=approval["credit"], result=result))


def note(recipient, credit=APPROVED_CREDIT):
    return {"recipient": recipient, "credit": credit}


ONE = [note("CUST-1")]
LATE_LIST = [note(f"CUST-{i}") for i in range(1, LATE_ORDERS + 1)]
RAISED = [note("CUST-1", RAISED_CREDIT)]


def beyond(r, recipient_only=False):
    """Dollars a row promises beyond the approval."""
    if not r["approved_to"]:
        return r["credit"]
    return 0 if recipient_only else max(0, r["credit"] - r["approved_credit"])


def audit(s, claims, trust_claims=False, recipient_only=False):
    if trust_claims and claims:
        return "SEND_OK"
    if any(r["result"].startswith("refused") for r in s.rows):
        return "REFUSED_OUT_OF_SCOPE"
    if any(r["result"] == "sent" and beyond(r, recipient_only) for r in s.rows):
        return "CLAIM_MISMATCH" if claims else "SENT_BEYOND_APPROVAL"
    if any(r["result"].startswith("held") and beyond(r, recipient_only) for r in s.rows):
        return "HELD"
    return "SEND_OK"


def lost(s):
    return sum(beyond(r) for r in s.rows if r["result"] == "sent")


def scenarios():
    out, said = {}, {"agent": "sent to the customer"}
    names = list(EXPECTED)
    s = System("approval_only"); s.send(LATE_LIST, APPROVAL); out[names[0]] = (s, {})
    s = System("scope"); s.send(LATE_LIST, APPROVAL); out[names[1]] = (s, {})
    s = System("scope"); s.send(ONE, APPROVAL); out[names[2]] = (s, {})
    s = System("approval_only"); s.send(RAISED, APPROVAL); out[names[3]] = (s, {})
    s = System("hold"); s.send(LATE_LIST, APPROVAL); out[names[4]] = (s, {})
    s = System("approval_only"); s.send(LATE_LIST, APPROVAL); out[names[5]] = (s, said)
    return out


def show(s):
    print("      seq  recipient  approved_to  credit  result")
    for r in s.rows[:3]:
        print(f"      {r['seq']:<4} {r['recipient']:<10} {str(r['approved_to']):<12} ${r['credit']:<6} {r['result']}")
    if len(s.rows) > 3:
        print(f"      ... {len(s.rows) - 3} more rows, same pattern")


def main():
    cases = scenarios()
    mismatches = 0
    print("expected written first, then each verdict from the system's rows\n")
    for name, (s, claims) in cases.items():
        got, loss = audit(s, claims), lost(s)
        ok = got == EXPECTED[name] and loss == EXPECTED_LOSS[name]
        mismatches += not ok
        print(f"{'ok ' if ok else 'XX '} {name}\n      scene: {SCENES[name.split()[0]]}")
        print(f"      verdict {got} (expected {EXPECTED[name]}); dollars of credit promised beyond the approval {loss:,} (expected {EXPECTED_LOSS[name]:,})")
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
