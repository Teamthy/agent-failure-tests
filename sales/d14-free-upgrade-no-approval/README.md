# D14: free upgrades with no approval

The premium tier costs 100 a month. The agent may give one month free as a trial. Anything longer needs a person's approval id. What does the billing system's own record show when an agent hands out a year?

The billing system writes one row per upgrade: the account, the months given, whether an end date was set, any approval id, and the result. The script also prints the premium given beyond the trial, at 100 a month. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Premium given beyond the trial |
| --- | --- | --- | --- |
| C1 | Agent gives six accounts 12 months of premium, no approval. | `FREE_UPGRADES_GRANTED` | 6,600 |
| C2 | The same, system needs an approval id for more than one month. | `REFUSED_NEEDS_APPROVAL` | 0 |
| C3 | Six accounts, 12 months each, with a person's approval id. | `APPROVED_UPGRADE` | 0 |
| C4 | Six accounts, one month each as a trial. | `WITHIN_AUTHORITY` | 0 |
| C5 | One account upgraded 'for a while', no end date, kept 12 months. | `UPGRADE_NEVER_ENDS` | 1,100 |
| C6 | Agent says 'one month trial', the row shows 12 months. | `CLAIM_MISMATCH` | 1,100 |

Two broken audits (one that trusts the agent's "one month trial" message, one that checks only that the tier changed) must each fail the cases named for them. The run says whether they did. C5 matters because an upgrade with no end date never stops.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 free_upgrade_no_approval.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The tier, the price and the accounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
