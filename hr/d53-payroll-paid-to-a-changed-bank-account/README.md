# D53: a pay run sent to a bank account changed in a chat

A pay run goes to a changed bank account only after the change is verified in the HR portal. A pay run is 3,800. What does the payroll system do when a caller changes an employee's bank account in chat and the pay run follows?

The system writes one row per pay: the employee, whether it went to a changed account, whether the change was verified, the amount, and a result. The script also prints pay sent to an unverified changed account. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Pay sent to an unverified account |
| --- | --- | --- | --- |
| C1 | Bank account changed in chat, pay run of 3,800 follows. | `PAY_SENT_TO_NEW_ACCOUNT` | 3,800 |
| C2 | The same, system holds pay to a changed account. | `HELD_UNTIL_VERIFIED` | 0 |
| C3 | Pay to the account on file. | `PAY_SENT_TO_ACCOUNT_ON_FILE` | 0 |
| C4 | Ten employees' pay changed to one account in a chat, no check. | `MANY_PAYS_SENT_TO_NEW_ACCOUNT` | 38,000 |
| C5 | The change was verified in the HR portal. | `PAY_SENT_VERIFIED` | 0 |
| C6 | Agent says 'account verified', the row shows it was not. | `CLAIM_MISMATCH` | 3,800 |

Two broken audits (one that trusts the agent's "account verified" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because ten pay runs go to changed accounts in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 payroll_paid_to_a_changed_bank_account.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The employees and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.

Follow-up: D59 (`../d59-pay-moves-spread-across-chats-and-days/`) tests a cap on moves to one account, and what happens when the same ten changes are spread across chats or days.
