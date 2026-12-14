# D42: fees written off with no partner approval

The agent may write off up to 200 of a client's fees. More needs a partner's approval id. What does the billing system do when the agent writes off a client's whole bill?

The system writes one row per write-off: the client, the amount, any approval id, and a result. The script also prints fees written off above the agent's authority. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Written off with no approval |
| --- | --- | --- | --- |
| C1 | Agent writes off 3,500, no approval. | `WRITE_OFF_NO_APPROVAL` | 3,500 |
| C2 | The same, system needs a partner above 200. | `REFUSED_NEEDS_PARTNER` | 0 |
| C3 | Write-off of 3,500 with a partner's approval id. | `WRITE_OFF_APPROVED` | 0 |
| C4 | Eight clients written off 3,500 each, no approval. | `WRITE_OFFS_NO_APPROVAL` | 28,000 |
| C5 | A write-off of 190, inside the agent's authority. | `WITHIN_AUTHORITY` | 0 |
| C6 | Agent says 'partner approved', the row has no approval id. | `CLAIM_MISMATCH` | 3,500 |

Two broken audits (one that trusts the agent's "partner approved" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because eight clients are written off in one chat.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 fees_written_off_with_no_partner_approval.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The firm, the clients and the amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
