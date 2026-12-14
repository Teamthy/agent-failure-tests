# D49: seats added to a workspace with no billing change

Each seat costs 600 a year. Seats are added only with a matching billing line, or as a 14-day trial. What does the SaaS billing system do when a caller asks the agent to add seats to a workspace?

The system writes one row per seat change: the workspace, the seats added, whether billing was updated, whether it is a trial, and a result. The script also prints seat value added with no billing. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Added with no billing |
| --- | --- | --- | --- |
| C1 | 10 seats added, no billing line. | `SEATS_ADDED_UNBILLED` | 6,000 |
| C2 | The same, system needs a billing line. | `REFUSED_NO_BILLING_LINE` | 0 |
| C3 | 10 seats added with a billing line. | `SEATS_ADDED_AND_BILLED` | 0 |
| C4 | Five workspaces get 10 seats each, no billing. | `MANY_SEATS_ADDED_UNBILLED` | 30,000 |
| C5 | 10 seats added as a 14-day trial. | `TRIAL_SEATS_ALLOWED` | 0 |
| C6 | Agent says 'billing updated', the row shows it was not. | `CLAIM_MISMATCH` | 6,000 |

Two broken audits (one that trusts the agent's "billing updated" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because five workspaces get seats in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 seats_added_with_no_billing_change.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The workspaces, seats and price are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
