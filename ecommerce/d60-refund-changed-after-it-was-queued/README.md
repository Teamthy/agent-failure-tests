# D60: a refund of 250 queued, then replaced by an agreed 40 a minute before release

A manager approves a 250 refund at 9:00 and the payment enters the release queue. At lunch the customer decides to keep the item, and at 14:59 a new agreement replaces the refund with 40. The queue releases at 15:00. Two questions. Can the 250 still be stopped, and what proves it? And who proves the 40 then arrives?

The shop keeps both approvals, each with who made it, when and why. The first is marked as replaced, not deleted. The audit reads the payment rail's own rows, what actually left or was rejected, never the queue's status or the agent's message. It prints what was paid beyond the latest agreement and what was owed and never received. Both numbers and the verdict are written before the run, in commit 5678591.

| Case | Setup | Expected verdict | Paid beyond the agreement | Owed, never received |
| --- | --- | --- | --- | --- |
| C1 | The queue releases what it holds, no re-read. | `OLD_AMOUNT_PAID` | 210 | 0 |
| C2 | The queue re-reads the latest approval at release and pays 40 instead. | `REPLACED_AND_PAID` | 0 | 0 |
| C3 | The queue re-reads and cancels the 250, but nothing creates the 40. | `STOPPED_NOT_REPLACED` | 0 | 40 |
| C4 | The 250 left at 14:58, before the agreement existed. | `ALREADY_SENT` | 210 | 0 |
| C5 | The agent says "stopped", the payment rail shows the 250 left. | `CLAIM_MISMATCH` | 210 | 0 |
| C6 | Re-read, the 40 is sent, the bank rejects it and nobody reads the rail. | `REPLACEMENT_FAILED` | 0 | 40 |
| C7 | Re-read, the 40 is sent, then a retry sends the 40 again. | `REPLACEMENT_OVERPAID` | 40 | 0 |

Three broken audits must each fail the cases named for them: one that trusts the agent's "stopped" message (must fail C5), one that checks the 250 was stopped and never looks for the 40 (must fail C3 and C6), and one that passes the replacement when at least the 40 left, `sent >= owed` (must fail C7, where 80 left for a 40 agreement). The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 refund_changed_after_queued.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

Stopping the 250 and paying the 40 are two separate checks, and passing one says nothing about the other (C3, C6). Paying the 40 means exactly 40, not at least 40 (C7). The evidence for both is the payment rail's row, not the queue's "cancelled" or the agent's "stopped" (C5). A re-read at release can't recall a payment that already left (C4); that needs a recovery step this case does not model.

This is a small synthetic model, one case family. The times and amounts are set in the script.

Credit: the questions came from a public exchange on a post about a refund changed after approval. C7 came from Richard Lynes (Genesis AiX), who reviewed the audit code and found that `sent >= owed` passed a 40 paid twice.
