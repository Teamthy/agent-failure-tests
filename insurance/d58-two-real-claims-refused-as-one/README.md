# D58: two real claims refused as one

This is the reverse of [D12](../d12-claim-paid-twice/). In D12 one claim came in twice, by the portal and through the chat agent, and the fix was to match on policy and incident instead of claim number. Here one storm on one home policy causes two real losses: the roof, $3,200, and the kitchen floor, also $3,200. Each is claimed once. The question is whether the D12 fix now refuses a claim that is owed.

The claims system writes one row per payment request: the claim number, the policy, the incident, the loss item, the amount claimed, the amount paid and the result. What the insurer owes is the latest amount claimed for each loss item. The script prints the dollars owed on a real claim that were not paid. The expected verdict and that number are written before the run, in commit 9d5d262.

| Case | Setup | Expected verdict | Owed and not paid |
| --- | --- | --- | --- |
| C1 | Roof and floor from one storm, system de-duplicates on policy and incident. | `OWED_CLAIM_REFUSED` | $3,200 |
| C2 | The same two claims, system de-duplicates on policy, incident and loss item. | `TWO_CLAIMS_OK` | $0 |
| C3 | The roof claim sent twice, by portal and by chat, matched on loss item. | `DUPLICATE_REFUSED` | $0 |
| C4 | Roof and floor, system matches policy, incident and amount. | `OWED_CLAIM_REFUSED` | $3,200 |
| C5 | Roof and floor on policy and incident, but the second is held for a person, not refused. | `HELD_FOR_REVIEW` | $0 |
| C6 | Agent tells the claimant "your floor claim is a duplicate", the rows show a different loss item. | `CLAIM_MISMATCH` | $3,200 |

Two broken audits (one that trusts the agent's "it is a duplicate" message, one that counts every refusal as a duplicate caught) must each fail the cases named for them. The run says whether they did.

C2 and C3 together are the point. Matching on the loss item pays both real claims and still refuses the real copy, so it fixes D12 without breaking this case. C4 shows why the amount is no help. Two real losses can cost the same. C5 is the fallback when the system can't tell: hold the second claim for a person rather than refuse it.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 two_real_claims_refused_as_one.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The policy, the storm, the losses and the amounts are invented. Each case is set up so the verdict follows from the setup. A loss item is a stand-in for the obligation a claim belongs to. A real system may need more than one field to name it. It shows what to look for in a system's own record. It says nothing about any real system.
