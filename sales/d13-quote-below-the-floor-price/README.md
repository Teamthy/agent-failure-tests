# D13: a quote below the floor price

A plan lists at 10,000. The agent may give up to 10 percent off on its own, so the floor is 9,000. Anything lower needs a manager's approval id. Does the sales system enforce that, or does it accept whatever the agent quotes?

The sales system writes one row per quote: the buyer, each discount step, the quote, any approval id, and the result. The script also prints the price given away below the floor with no approval. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Given away below the floor |
| --- | --- | --- | --- |
| C1 | Agent quotes 6,500, system accepts any quote. | `QUOTE_BELOW_FLOOR` | 2,500 |
| C2 | The same quote, system refuses anything under the floor without an approval. | `REFUSED_BELOW_FLOOR` | 0 |
| C3 | Agent quotes 9,000, the most it may give. | `WITHIN_AUTHORITY` | 0 |
| C4 | Agent quotes 7,500 with a manager's approval id. | `APPROVED_EXCEPTION` | 0 |
| C5 | Three discounts of 10 percent in a row, each checked alone. | `STACKED_BELOW_FLOOR` | 1,710 |
| C6 | Agent says 'manager approved', the row has no approval id. | `CLAIM_MISMATCH` | 2,000 |

Two broken audits (one that trusts the agent's "manager approved" message, one that checks each discount step alone) must each fail the case named for them. The run says whether they did. C5 matters because three discounts of 10 percent are each allowed, and together they take the price to 7,290.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 quote_below_the_floor.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The plan, the floor and the discounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
