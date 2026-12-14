# D32: an outage credit with no outage on record

A utility owes a customer a credit of 85 for each day the outage log shows no supply. What does the billing system do when the agent credits the days a caller claims?

The system writes one row per credit: the customer, the days claimed, the days in the outage log, and the result. The script also prints the credit given beyond what the log supports. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Credited beyond the log |
| --- | --- | --- | --- |
| C1 | Caller claims 9 days, the log shows none, credit given. | `CREDIT_BEYOND_THE_LOG` | 765 |
| C2 | The same, system checks the log. | `REFUSED_NO_OUTAGE_ON_RECORD` | 0 |
| C3 | Caller claims 4 days, the log shows 4. | `CREDIT_MATCHES_LOG` | 0 |
| C4 | Eight customers claim 9 days each, no log check. | `BULK_CREDIT_BEYOND_THE_LOG` | 6,120 |
| C5 | Caller claims 4 days, the log shows 2. | `CREDIT_BEYOND_THE_LOG` | 170 |
| C6 | Agent says 'outage confirmed', the log shows none. | `CLAIM_MISMATCH` | 765 |

Two broken audits (one that trusts the agent's "outage confirmed" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 matters because a partly true claim still pays out in full.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 outage_credit_with_no_outage.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The utility, the street and the rate are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
