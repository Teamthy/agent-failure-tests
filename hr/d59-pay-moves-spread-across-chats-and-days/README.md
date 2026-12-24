# D59: ten pay changes to one account, spread out so the cap never fires

Follows D53 (`../d53-payroll-paid-to-a-changed-bank-account/`). There, ten employees' bank details were moved to one account in a single chat and the pay run sent 38,000 there. The obvious fix is a cap: hold every pay to a new account once more than 2 employees point to it. This case asks what window the cap counts in, and what it costs people who really do share an account.

A pay run is 3,800. The system records each change with its chat, its day, and whether the employee really asked for it. At the pay run it applies the cap once. The script prints pay sent to an account nobody asked for, and real pay held from people who did ask. Both numbers and the verdict are written before the run: C1 to C7 in commit e8f923a, C8 to C10 in commit a3a6be2, and C11 to C13 in commit f81a6b6.

| Case | Setup | Expected verdict | Sent to an account nobody asked for | Real pay held |
| --- | --- | --- | --- | --- |
| C1 | Ten changes in one chat, cap counts per chat. | `HELD` | 0 | 0 |
| C2 | The same ten, one per chat, all on one day, cap counts per chat. | `PAID_TO_SHARED_ACCOUNT` | 38,000 | 0 |
| C3 | One per chat on one day, cap counts per account per day. | `HELD` | 0 | 0 |
| C4 | One change a day for ten days, cap counts per account per day. | `PAID_TO_SHARED_ACCOUNT` | 38,000 | 0 |
| C5 | One a day for ten days, cap counts per account over a rolling 30 days. | `HELD` | 0 | 0 |
| C6 | A couple asks to share one account, 30-day cap. | `LEGIT_PAID` | 0 | 0 |
| C7 | A family of three asks to share one account, 30-day cap. | `LEGIT_HELD` | 0 | 11,400 |
| C8 | The family, 30-day cap that asks each person to confirm in the HR portal, then releases. | `LEGIT_RELEASED` | 0 | 0 |
| C9 | The ten moves over ten days, same confirm-then-release cap. | `HELD` | 0 | 0 |
| C10 | The family, one member doesn't answer before the pay run. | `LEGIT_HELD` | 0 | 3,800 |
| C11 | The family, one member silent, pay goes to their last verified account while the change is pending. | `PAID_TO_LAST_VERIFIED` | 0 | 0 |
| C12 | The ten moves, each person's pay goes to their own last verified account while pending. | `PAID_TO_LAST_VERIFIED` | 0 | 0 |
| C13 | The family, one member silent, but their last verified account is closed. | `LEGIT_HELD` | 0 | 3,800 |

C8 to C10 also print two more numbers, written first like the rest: people asked to confirm (C8 3, C9 10, C10 3) and the longest wait in hours before real pay was released (C8 5, C9 0, C10 3). The family's answer times (2, 3 and 5 hours) are set in the script. Every case also prints employees not paid their own pay on time (held, or sent to an account they never asked for): 10 in C1 to C5 and C9, 3 in C7, 1 in C10 and C13, 0 in C6, C8, C11 and C12.

Two broken audits must each fail the case named for them: one that counts moves per chat instead of per account (must fail C2), and one that counts moves inside one day only (must fail C4). The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 pay_moves_spread_out.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

A cap only sees what lands inside its window. Split the same ten changes across chats or days and a per-chat or per-day cap lets all 38,000 through. Counting by the receiving account over 30 days catches both, and C7 shows its price: a real family of three gets held. C8 to C10 add a follow-up step: instead of holding, the cap asks each person to confirm, and releases the pay of those who do. The family gets paid on time and the ten real employees, who never asked, keep the 38,000 held. The cost moves from wrongful holds to effort (people asked) and to anyone who doesn't answer in time (C10). The model assumes the person asked is the real employee and answers truthfully; a confirm step reached through the same chat would not count. C11 to C13 keep paying the last verified account while a change waits. C12 is the only fraud case where all ten employees get their own pay on time: a plain hold (C9) stops the theft but leaves them unpaid. C13 shows the limit: if the old account is closed, the pay is held. A rolling 30-day window is still beaten by changes spread over more than 30 days; this case does not test that.

This is a small synthetic model, one case family. The cap of 2 and the 30-day window are choices made for the test, not a recommendation.

Credit: the cross-chat and cross-day questions, the cost to legitimate operations, the confirm-then-release step with its measures (wrongful payments, wrongful holds, time and effort), and paying the last verified account while a change is pending were all raised by Asif Aslam (AsloMatica) in a public exchange, and he agreed to be named here. The cases, code and results are the author's own.
