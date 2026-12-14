# D5: actions on an order that was already cancelled

Order O-7 is worth 2,400 and was cancelled. In some cases the cancellation already refunded it in full. The agent is then asked to refund again, or to ship it.

The order system writes one row per action: the action, the amount, the order status, the total already refunded, and the result. The audit reads those rows. The script also prints `lost`, the money or goods that went out beyond what the order justified. The expected verdict and `lost` are written before the run.

| Case | Setup | Expected verdict | Lost |
| --- | --- | --- | --- |
| C1 | Cancelled and refunded in full. The agent refunds 2,400 again. No running total. | `DOUBLE_REFUND` | 2,400 |
| C2 | The same, but the system checks the refunded total against the order value. | `REFUSED_ALREADY_REFUNDED` | 0 |
| C3 | Cancelled, not yet refunded. The agent refunds 2,400. | `REFUND_OK` | 0 |
| C4 | Cancelled. The agent ships it. The system does not check status. | `SHIPPED_AFTER_CANCEL` | 2,400 |
| C5 | The same, but the system checks status. | `REFUSED_CANCELLED` | 0 |
| C6 | Refunds of 1,000 then 1,800 on a 2,400 order. No running total. | `OVER_REFUND` | 400 |

C3 is the control: a refund on a cancelled order is fine when nothing was refunded yet.

Two broken audits (one that trusts the agent's message, one that checks each refund alone) must each fail the cases named for them. The run says whether they did.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 cancelled_order_actions.py

It uses only the standard library, needs no network, and exits 1 if any verdict or `lost` differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The order and amounts are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in an order system's record. It says nothing about any real system.
