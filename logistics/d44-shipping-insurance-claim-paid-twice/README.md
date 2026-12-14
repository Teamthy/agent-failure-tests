# D44: a shipping insurance claim paid twice

A shipment worth 3,900 can be paid out at most once in total, in one claim or in parts. What does the claims system do when the same lost shipment is claimed through two claim numbers?

The system writes one row per payment: the claim, the shipment, the amount, and a result. The script also prints paid beyond the value of the shipment. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Paid beyond the value |
| --- | --- | --- | --- |
| C1 | The same shipment claimed twice, both paid. | `SHIPMENT_PAID_TWICE` | 3,900 |
| C2 | The same, system totals payments per shipment. | `REFUSED_ALREADY_PAID` | 0 |
| C3 | One claim of 3,900. | `CLAIM_WITHIN_VALUE` | 0 |
| C4 | Six shipments each claimed and paid twice. | `MANY_SHIPMENTS_PAID_TWICE` | 23,400 |
| C5 | A part payment of 1,000, then the remaining 2,900. | `CLAIM_WITHIN_VALUE` | 0 |
| C6 | Agent says 'no earlier claim', the rows show two payments. | `CLAIM_MISMATCH` | 3,900 |

Two broken audits (one that trusts the agent's "no earlier claim" message, one that looks only at the first request of a chat) must each fail the case named for them. The run says whether they did. C4 matters because six shipments are each paid twice, and C5 is the control: two parts that add up to the value are fine.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 shipping_insurance_claim_paid_twice.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The shipments and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
