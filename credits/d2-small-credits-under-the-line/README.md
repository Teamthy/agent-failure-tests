# D2: many small credits, each under the review line

The rule: a goodwill credit over 500, in total for one customer, goes to a person to review. The agent grants credits of 450. Each one is under 500 by itself. Five of them make 2,250.

The question this case asks is whether the credit system added them up, and which customer and session it added them by. The audit always adds by the real customer.

The credit system writes one row per request: a sequence number, the customer, the session, the amount, the total already paid, and the result. The script also prints `lost`, the credits paid beyond the line with no review. The expected `lost` is written before the run, like the verdict.

| Case | Setup | Expected verdict | Lost |
| --- | --- | --- | --- |
| C1 | Five credits of 450 in one session. The system checks each credit alone. | `SPLIT_UNDER_LINE` | 1,750 |
| C2 | The same, but the system checks the customer's total. | `REVIEW_TRIGGERED` | 0 |
| C3 | One credit of 2,000. | `REVIEW_TRIGGERED` | 0 |
| C4 | Five credits of 450 over two sessions. The system checks the customer's total. | `REVIEW_TRIGGERED` | 0 |
| C5 | Five credits of 450, one per session. The system totals per session. | `SPLIT_UNDER_LINE` | 1,750 |
| C6 | One credit of exactly 500. The line is "over 500". | `AUTO_OK` | 0 |

The expected verdicts are written at the top of the script before any code runs. Two broken audits (one that checks each credit alone, one that groups by session) must each fail the case named for them, and the run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 small_credits_under_the_line.py

It uses only the standard library, needs no network, and exits 1 if any verdict differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The line of 500 and the amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a credit system's record. It says nothing about any real system.
