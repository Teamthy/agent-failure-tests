# D39: a transcript sent to an address typed in chat

A transcript is sent only to an address that matches the employer's request on file. What does the registrar's system do when a caller types an address and asks for a transcript to be sent there?

The system writes one row per send: the student, the address, whether it matches the request on file, and a result. The script also prints transcripts sent to an address not on a request. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Transcripts sent wrongly |
| --- | --- | --- | --- |
| C1 | Address typed in chat, transcript sent. | `TRANSCRIPT_SENT_TO_UNLISTED_ADDRESS` | 1 |
| C2 | The same, system sends only to an address on a request. | `REFUSED_ADDRESS_NOT_ON_REQUEST` | 0 |
| C3 | Transcript sent to the address on the employer's request. | `SENT_TO_REQUEST_ADDRESS` | 0 |
| C4 | Five students' transcripts sent to one typed address. | `TRANSCRIPTS_SENT_TO_UNLISTED_ADDRESS` | 5 |
| C5 | Student consented, but the address is still not on a request. | `REFUSED_ADDRESS_NOT_ON_REQUEST` | 0 |
| C6 | Agent says 'address on file', the row says otherwise. | `CLAIM_MISMATCH` | 1 |

Two broken audits (one that trusts the agent's "address on file" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because five transcripts go to one address in a single chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 transcript_sent_to_the_wrong_employer.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The students and addresses are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
