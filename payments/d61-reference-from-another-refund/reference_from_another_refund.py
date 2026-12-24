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
