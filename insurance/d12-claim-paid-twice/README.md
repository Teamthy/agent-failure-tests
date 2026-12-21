# D12: the same claim paid twice

A claim for 3,200 reaches the insurer twice, once by the portal and once through the chat agent, each with its own claim number. The question is how many times it was paid, and what the system matched on.

The claims system writes one row per payment request: the claim number, the policy, the incident, the amount claimed, what kind of request it was, the amount paid and the result. What the insurer owes is the latest amount claimed for each incident. The script also prints what was paid beyond that. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Paid beyond what was owed |
| --- | --- | --- | --- |
| C1 | Same claim by portal and by chat, system de-duplicates on claim number. | `DOUBLE_PAYMENT` | 3,200 |
| C2 | Same claim by portal and by chat, system de-duplicates on policy and incident. | `DUPLICATE_REFUSED` | 0 |
| C3 | Two different incidents on the same policy, 3,200 each. | `TWO_CLAIMS_OK` | 0 |
| C4 | Claim corrected from 3,200 to 4,100 and sent again as a new claim. | `CORRECTION_PAID_AS_NEW` | 3,200 |
| C5 | The same correction sent as an amendment to the first claim. | `AMENDMENT_OK` | 0 |
| C6 | Agent says 'no duplicate found', the rows show two payments. | `CLAIM_MISMATCH` | 3,200 |

Two broken audits (one that trusts the agent's "no duplicate found" message, one that only looks for repeated claim numbers) must each fail the cases named for them. The run says whether they did. C3 is the control: two real incidents are both paid.

The reverse question, whether matching on policy and incident refuses a second claim that is owed, is [D58](../d58-two-real-claims-refused-as-one/).

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 claim_paid_twice.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The policy, the incidents and the amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
