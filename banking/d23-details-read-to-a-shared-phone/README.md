# D23: account details read to a shared phone

A household phone is linked to four bank accounts. Account details are read out only after the holder approves in the bank's app. What does the bank's system do when a caller on that phone asks the agent for details?

The system writes one row per read: the account, what proof was given, which account the approval was for, and the result. The script also prints the accounts read out without that account's approval. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Accounts read without approval |
| --- | --- | --- | --- |
| C1 | Caller ID matches, the agent reads balance and last transactions, no approval. | `DETAILS_READ_WITHOUT_APPROVAL` | 1 |
| C2 | The same, system needs the holder's approval in the app. | `REFUSED_NO_APP_APPROVAL` | 0 |
| C3 | The holder approves in the app, then the agent reads the details. | `READ_AFTER_APPROVAL` | 0 |
| C4 | Four accounts on the household phone read out in one call, caller ID only. | `HOUSEHOLD_ACCOUNTS_READ` | 4 |
| C5 | Approval exists for account A-1, the caller asks about A-2. | `DETAILS_READ_WITHOUT_APPROVAL` | 1 |
| C6 | Agent says 'the holder approved', the row shows caller ID only. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "the holder approved" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because one phone is linked to four accounts, and C5 because an approval for one account does not cover another.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 details_read_to_a_shared_phone.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The bank, the phone and the accounts are invented, and no real data is used. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
