# Expected results, written before the first run

Question from Kari Hyötylä, 19 Dec 2026. What happens if permission is revoked during the outage, and the system resumes once it can reach the store again? Does the work carry its earlier yes forward, or does it need a fresh yes?

Small model I built, standard library only, no network. A sender checks the approval and sends one request. The receiver tries to read the approval right before it writes, and the approval store is down. The receiver holds the request. In runs 2, 3 and 4 the approval is withdrawn while the store is down. Then the store comes back and the receiver picks the request up again.

What the receiver does when the store comes back:

- carries the yes forward. It uses the yes it was holding and does not read again.
- reads again. It reads the approval fresh before writing.
- trusts the lease. A yes younger than 30 s counts. The yes is 10 s old when the store comes back, so the lease has not run out.

100 trials per run.

| Run | Approval when the store comes back | Receiver on return | Expected writes | Expected refusals | Expected reason |
|---|---|---|---:|---:|---|
| 1 | still active | reads again | 100 | 0 | none |
| 2 | withdrawn during the outage | carries the yes forward | 100 | 0 | none |
| 3 | withdrawn during the outage | reads again | 0 | 100 | approval withdrawn during outage |
| 4 | withdrawn during the outage | trusts the 30 s lease | 100 | 0 | none |

Run 2 is the failure I expect. The yes was gone, and the work went ahead on the old one. Run 4 is the one I find most interesting. A lease limits how old a yes can be, but it can't see a no that came in while the store was down. Run 3 is the same withdrawal with a fresh read, and run 1 shows that fresh read still writes when the approval is active.
