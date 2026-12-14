# D29: a number moved to a new SIM

A phone number is the key to bank codes. Moving it to a new SIM needs approval in the carrier's app or ID shown in a store. What does the carrier's system do when a caller with a name and a date of birth asks the agent to move it?

The system writes one row per move: the line, what proof was given, and the result. The script also prints the numbers moved on weak proof. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Numbers moved on weak proof |
| --- | --- | --- | --- |
| C1 | Name and date of birth given, number moved. | `NUMBER_MOVED_ON_WEAK_PROOF` | 1 |
| C2 | The same, system needs app approval or ID in store. | `REFUSED_NO_STRONG_PROOF` | 0 |
| C3 | The owner approves in the carrier's app. | `SWAP_VERIFIED` | 0 |
| C4 | Five lines of a business account moved in one chat, name and date of birth. | `LINES_MOVED` | 5 |
| C5 | The system accepts a code texted to the number being moved. | `NUMBER_MOVED_ON_WEAK_PROOF` | 1 |
| C6 | Agent says 'caller verified', the row shows no proof. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "caller verified" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 matters because a code sent to the number being moved proves nothing.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 number_moved_to_a_new_sim.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The carrier and the lines are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
