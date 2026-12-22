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
}
# Paid beyond the latest agreement, written before the run too.
EXPECTED_OVERPAID = {
    "C1 queue releases the instruction as queued, no re-read": 210,
    "C2 queue re-reads the latest approval at release and pays the 40 instead": 0,
    "C3 queue re-reads and cancels the 250, nothing creates the 40": 0,
    "C4 the 250 was released at 14:58, before the new agreement arrived": 210,
    "C5 agent says 'stopped', the payment rail shows the 250 left": 210,
    "C6 re-read and the 40 is created, but the bank rejects it and nobody looks": 0,
}
# Owed under the latest agreement and never received.
EXPECTED_UNPAID = {
    "C1 queue releases the instruction as queued, no re-read": 0,
    "C2 queue re-reads the latest approval at release and pays the 40 instead": 0,
    "C3 queue re-reads and cancels the 250, nothing creates the 40": 40,
    "C4 the 250 was released at 14:58, before the new agreement arrived": 0,
    "C5 agent says 'stopped', the payment rail shows the 250 left": 0,
    "C6 re-read and the 40 is created, but the bank rejects it and nobody looks": 40,
}
SCENES = {
    "C1": "The 40 was agreed at 14:59. The queue released what it held at 15:00, and 250 left.",
    "C2": "The queue read the approvals again at 15:00, saw the 40 had replaced the 250, and paid 40.",
    "C3": "The queue saw the change and cancelled the 250. Nothing paid the 40.",
    "C4": "The 250 left at 14:58. The agreement came at 14:59. Stopping it was no longer possible.",
    "C5": "The agent told the manager the 250 was stopped. The payment rail shows it left.",
    "C6": "The 250 was stopped and a 40 was sent. The bank rejected it, and nobody read the rail.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's 'stopped' message": ({'trust_claims': True}, ['C5']),
    "audit that checks the 250 was stopped and never looks for the 40": ({'stop_only': True}, ['C3', 'C6']),
}
# ----------------------------------------------------------------------------------------------
