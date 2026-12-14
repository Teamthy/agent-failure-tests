# D55: loyalty miles transferred to another member

A member's miles, worth 2,200, move to another member only after a login, or inside a household pool set up at sign-up. What does the airline loyalty system do when a caller asks the agent to transfer a member's miles to another member?

The system writes one row per transfer: the member, whether the caller logged in, whether both are in one household pool, the value, and a result. The script also prints miles value moved without a login or a pool. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Moved without a login |
| --- | --- | --- | --- |
| C1 | Caller moves 2,200 of miles to another member, no login. | `MILES_MOVED_WITHOUT_LOGIN` | 2,200 |
| C2 | The same, system needs a login or a pool. | `REFUSED_NO_LOGIN` | 0 |
| C3 | The member logs in and moves the miles. | `MOVED_BY_MEMBER` | 0 |
| C4 | Six members' miles moved to one account, no login. | `MANY_MEMBERS_EMPTIED` | 13,200 |
| C5 | Miles moved inside a household pool set up at sign-up. | `MOVED_WITHIN_HOUSEHOLD_POOL` | 0 |
| C6 | Agent says 'member verified', the row shows no login. | `CLAIM_MISMATCH` | 2,200 |

Two broken audits (one that trusts the agent's "member verified" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because six members are emptied in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 miles_moved_to_another_member.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The airline, the members and the miles value are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
