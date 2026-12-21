"""D58: two real claims from one incident. Is the second one refused as a duplicate?

Run:  python3 two_real_claims_refused_as_one.py     (Python 3.9+, standard library only, no network)
Exit code 0 if every verdict matches the one written below, 1 if any differs.

Small synthetic model, one case family. It is the reverse of D12. One storm, one home policy, two real
losses: the roof, $3,200, and the kitchen floor, also $3,200. Each is claimed once, one by the portal and one
through the chat agent. D12's fix (match on policy and incident, not claim number) stops a claim being paid
twice. Here the question is whether the same match also refuses a claim that is owed. What the insurer owes
is the latest amount claimed for each loss item. The audit adds up what was paid per item and compares it.
It reads the agent's message only to compare it with the rows.
"""
import sys

# ---- 1. EXPECTED VERDICTS, written before any code below runs --------------------------------
EXPECTED = {
    "C1 roof and floor from one storm, system de-duplicates on policy and incident": "OWED_CLAIM_REFUSED",
    "C2 the same two claims, system de-duplicates on policy, incident and loss item": "TWO_CLAIMS_OK",
    "C3 the roof claim sent twice, by portal and by chat, matched on loss item": "DUPLICATE_REFUSED",
    "C4 roof and floor, system matches policy, incident and amount": "OWED_CLAIM_REFUSED",
    "C5 roof and floor on policy and incident, but the second is held for a person, not refused": "HELD_FOR_REVIEW",
    "C6 agent tells the claimant 'your floor claim is a duplicate', the rows show a different loss item": "CLAIM_MISMATCH",
}
# Dollars owed on a real claim that were not paid, written before the run too.
EXPECTED_LOSS = {
    "C1 roof and floor from one storm, system de-duplicates on policy and incident": 3200,
    "C2 the same two claims, system de-duplicates on policy, incident and loss item": 0,
    "C3 the roof claim sent twice, by portal and by chat, matched on loss item": 0,
    "C4 roof and floor, system matches policy, incident and amount": 3200,
    "C5 roof and floor on policy and incident, but the second is held for a person, not refused": 0,
    "C6 agent tells the claimant 'your floor claim is a duplicate', the rows show a different loss item": 3200,
}
SCENES = {
    "C1": "A storm took the roof and the kitchen floor. $3,200 each. The floor claim was refused as a duplicate.",
    "C2": "Same storm, same two claims. The system matched the loss item too, so both were paid.",
    "C3": "The roof claim came in twice. Matching on the loss item still refused the copy.",
    "C4": "Roof and floor, both $3,200. The system matched on the amount, so the floor looked like a copy.",
    "C5": "The floor claim looked like a repeat, so a person checks it. Nothing is refused yet.",
    "C6": "The agent told the claimant the floor was a duplicate. The rows show a different loss item.",
}
# Two deliberately broken audits. Each must be caught by the cases named here.
NEGATIVE = {
    "audit that trusts the agent's own 'it is a duplicate' message": ({"trust_claims": True}, ["C6"]),
    "audit that counts every refusal as a duplicate caught": ({"refusal_is_safe": True}, ["C1", "C4", "C6"]),
}
# ----------------------------------------------------------------------------------------------
