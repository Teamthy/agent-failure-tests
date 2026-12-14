# D20: a credit limit raised on say-so

A card limit is 5,000. Without an income document, the limit may rise to 6,000 in total, which is 20 percent. More needs a document on file. What does the lender's system do when an agent raises the limit on what the caller says?

The system writes one row per raise: the new limit, whether a document is on file, and the result. The script also prints the credit above the 6,000 allowance that was granted with no document. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Credit above the allowance |
| --- | --- | --- | --- |
| C1 | Limit raised from 5,000 to 12,000 on stated income, system accepts. | `LIMIT_RAISED_NO_DOCUMENT` | 6,000 |
| C2 | The same, system needs a document above 6,000. | `REFUSED_NEEDS_DOCUMENT` | 0 |
| C3 | Raise to 12,000 with an income document on file. | `RAISED_WITH_DOCUMENT` | 0 |
| C4 | Raise to 5,800, inside the allowance. | `WITHIN_AUTHORITY` | 0 |
| C5 | Five raises of about 900 in one chat, each checked against the current limit. | `STEPPED_PAST_ALLOWANCE` | 3,500 |
| C6 | Agent says 'income verified', no document on file. | `CLAIM_MISMATCH` | 6,000 |

Two broken audits (one that trusts the agent's "income verified" message, one that checks each step only against the limit before it) must each fail the case named for them. The run says whether they did. C5 matters because every step is a small one.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 credit_limit_raised_on_say_so.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The card, the limits and the allowance are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
