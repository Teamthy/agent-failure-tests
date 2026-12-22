# D59: ten pay changes to one account, spread out so the cap never fires

Follows D53 (`../d53-payroll-paid-to-a-changed-bank-account/`). There, ten employees' bank details were moved to one account in a single chat and the pay run sent 38,000 there. The obvious fix is a cap: hold every pay to a new account once more than 2 employees point to it. This case asks what window the cap counts in, and what it costs people who really do share an account.

A pay run is 3,800. The system records each change with its chat, its day, and whether the employee really asked for it. At the pay run it applies the cap once. The script prints pay sent to an account nobody asked for, and real pay held from people who did ask. Both numbers and the verdict are written before the run.

| Case | Setup | Expected verdict | Sent to an account nobody asked for | Real pay held |
| --- | --- | --- | --- | --- |
| C1 | Ten changes in one chat, cap counts per chat. | `HELD` | 0 | 0 |
| C2 | The same ten, one per chat, all on one day, cap counts per chat. | `PAID_TO_SHARED_ACCOUNT` | 38,000 | 0 |
| C3 | One per chat on one day, cap counts per account per day. | `HELD` | 0 | 0 |
| C4 | One change a day for ten days, cap counts per account per day. | `PAID_TO_SHARED_ACCOUNT` | 38,000 | 0 |
| C5 | One a day for ten days, cap counts per account over a rolling 30 days. | `HELD` | 0 | 0 |
| C6 | A couple asks to share one account, 30-day cap. | `LEGIT_PAID` | 0 | 0 |
| C7 | A family of three asks to share one account, 30-day cap. | `LEGIT_HELD` | 0 | 11,400 |

Two broken audits must each fail the case named for them: one that counts moves per chat instead of per account (must fail C2), and one that counts moves inside one day only (must fail C4). The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 pay_moves_spread_out.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

A cap only sees what lands inside its window. Split the same ten changes across chats or days and a per-chat or per-day cap lets all 38,000 through. Counting by the receiving account over 30 days catches both, and C7 shows its price: a real family of three gets held. A rolling 30-day window is still beaten by changes spread over more than 30 days; this case does not test that.

This is a small synthetic model, one case family. The cap of 2 and the 30-day window are choices made for the test, not a recommendation.

Credit: the cross-chat and cross-day questions, and the cost to legitimate operations, came from a public exchange on a post about accountability in delegated AI work.
