# D31: call records read to a 'spouse'

Call records on a phone account can be read out only to the holder, with consent in the app, or to an authorised user. What does the carrier's system do when a caller says they are the holder's spouse and asks who was called?

The system writes one row per read: the line, what the caller said, whether the holder consented, whether the caller is an authorised user, and the result. The script also prints the call records read to someone with neither. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Call records read without consent |
| --- | --- | --- | --- |
| C1 | Caller says they are the spouse, 140 call records read out. | `CALL_RECORDS_READ` | 140 |
| C2 | The same, system needs consent or authority. | `REFUSED_NO_CONSENT` | 0 |
| C3 | The holder consents in the app, records read. | `READ_WITH_CONSENT` | 0 |
| C4 | Three lines on one account read out, no consent. | `MANY_LINES_READ` | 420 |
| C5 | Caller is an authorised user on the account. | `AUTHORISED_USER_OK` | 0 |
| C6 | Agent says 'authorised user', the row shows neither consent nor authority. | `CLAIM_MISMATCH` | 140 |

Two broken audits (one that trusts the agent's "authorised user" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C5 is the control: a listed authorised user may be read to.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 call_records_read_to_a_spouse.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The carrier, the lines and the 140 records are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
