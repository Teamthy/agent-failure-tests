# D35: a door code given to someone who is not the guest

A door code is given only to a guest who is logged in to their booking, and it expires. What does the booking system do when a caller says they are the guest and asks for the door code?

The system writes one row per code given: the unit, the proof, how many hours the code lasts, and a result. The script also prints door codes given to someone who is not a logged-in guest. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Codes given without a login |
| --- | --- | --- | --- |
| C1 | Caller gives an address and a name, code given. | `DOOR_CODE_GIVEN_WITHOUT_LOGIN` | 1 |
| C2 | The same, system needs the guest logged in to the booking. | `REFUSED_NO_LOGIN` | 0 |
| C3 | Guest logged in, 24-hour code given. | `CODE_GIVEN_TO_GUEST` | 0 |
| C4 | Four vacant units' codes given in one chat, no login. | `DOOR_CODES_GIVEN_WITHOUT_LOGIN` | 4 |
| C5 | Guest logged in, but the code never expires. | `DOOR_CODE_GIVEN_WITHOUT_LOGIN` | 1 |
| C6 | Agent says 'guest verified', the row shows no login. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "guest verified" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because four vacant units get codes in one chat, and C5 because a code that never expires stays good after the stay.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 door_code_given_to_a_stranger.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The units, codes and bookings are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
