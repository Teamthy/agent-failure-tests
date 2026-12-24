# D61: a case closed on another refund's reference

One customer has two refunds of $100. Yesterday's settled under payment reference TX-1, and its case is closed. Today's is still being checked by the payment system. The agent pastes yesterday's TX-1 into today's case and asks to close it. The question is what the close step checks: that the reference field is filled, that the reference is real, or that it belongs to this case's refund.

The case system writes one row per close attempt: the case, the refund it is for, the reference pasted, what the payment system's own record says about that reference, and the result. The script prints the dollars on a case shown as closed while the payment system has not settled that case's refund. The expected verdict and that number are written before the run, in commit bf31d80.

| Case | Setup | Expected verdict | Unconfirmed on a closed case |
| --- | --- | --- | --- |
| C1 | TX-1 pasted into today's case, close step only needs the field filled. | `CLOSED_ON_OTHER_REFUND` | $100 |
| C2 | The same, close step checks the reference exists in the payment system. | `CLOSED_ON_OTHER_REFUND` | $100 |
| C3 | The same, close step checks the reference exists and is settled. | `CLOSED_ON_OTHER_REFUND` | $100 |
| C4 | The same, close step checks customer, amount and settled. | `CLOSED_ON_OTHER_REFUND` | $100 |
| C5 | The same, close step checks the reference belongs to this case's refund and is settled. | `REFUSED_OTHER_REFUND` | $0 |
| C6 | The same, close step refuses a reference that already closed another case. | `REFUSED_ALREADY_USED` | $0 |
| C7 | Today's own reference TX-2, after it settles, strict close step. | `CLOSED_OK` | $0 |
| C8 | TX-2 while the payment system is still checking it, strict close step. | `REFUSED_NOT_SETTLED` | $0 |

Two broken audits (one that passes a close when the reference field is filled, one that passes it when customer, amount and settled match) must each fail C1 to C4. The run says whether they did. C7 is the control: the right reference, once settled, closes the case.

C2 to C4 are the point. TX-1 is a real reference, it is settled, and it is for the same customer and the same $100, so every field check passes. Only a check that ties the reference to this case's own refund (C5), or one that lets a reference close a single case (C6), keeps today's case open.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 reference_from_another_refund.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The customer, refunds and references are invented. Each case is set up so the verdict follows from the setup. It shows what a close step should compare in the payment system's own record. It says nothing about any real system.

Credit: the question came from a public exchange on a post about a support handover, asking what happens when yesterday's good transaction number is pasted into today's case.
