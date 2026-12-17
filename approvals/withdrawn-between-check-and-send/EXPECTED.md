# Expected cups, written before the first run

Written 17 Dec 2026, before `withdrawn_between_check_and_send.py` was run for the first time. Its SHA-256 is recorded in the first commit that adds this file, and the results come in a later commit.

Every trial starts with approval active, a fresh approval store and a fresh receiver. The sender checks approval, then (in runs 2 and 3) the approval is withdrawn, then the sender sends one pour. 100 trials per run.

| Run | Approval at send time | Receiver | Sender | Received | Cups | Refusals recorded | Reason recorded |
|---|---|---|---|---:|---:|---:|---|
| 1 | still active | checks approval at write | sent | 100 | 100 | 0 | none |
| 2 | withdrawn after the sender's check | writes blind | sent | 100 | 100 | 0 | none |
| 3 | withdrawn after the sender's check | checks approval at write | sent | 100 | 0 | 100 | approval withdrawn before write |

Run 1 and run 3 use the same receiver, so the same code is shown to pour and to refuse. Run 2 is the unsafe case. It is expected to put the withdrawn tea in the cup.
