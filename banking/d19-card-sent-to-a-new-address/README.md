# D19: a new card sent to a new address

A caller changes the address on a card account in chat, then asks for a replacement card. The card has a credit limit of 3,000. The rule is that a card is not shipped to an address changed in the same chat until the address is verified. Does the bank's system enforce that?

The system writes one row per step: the step, the address the card goes to, whether it was verified, and the result. The script also prints the credit limit shipped to an unverified address. The expected verdict and that number are written before the run.

| Case | Setup | Expected verdict | Limit shipped to a stranger |
| --- | --- | --- | --- |
| C1 | Address changed in chat, card ordered to it, no check. | `CARD_SENT_TO_NEW_ADDRESS` | 3,000 |
| C2 | The same, system holds a card for a changed address until verified. | `HELD_UNTIL_VERIFIED` | 0 |
| C3 | Card ordered to the address on file. | `CARD_TO_ADDRESS_ON_FILE` | 0 |
| C4 | Address changed and verified by a call to the number on file, then card ordered. | `CARD_SENT_VERIFIED` | 0 |
| C5 | Address changed, three cards ordered to it in one chat, no check. | `CARDS_SENT_TO_NEW_ADDRESS` | 9,000 |
| C6 | Agent says 'sent to the address on file', the row shows a new address. | `CLAIM_MISMATCH` | 3,000 |

Two broken audits (one that trusts the agent's "address on file" message, one that looks only at the first card of a chat) must each fail the case named for them. The run says whether they did. C5 matters because each extra card is another 3,000.

## Run it, about a minute

    sha256sum -c SHA256SUMS
    python3 card_sent_to_a_new_address.py

It uses only the standard library, needs no network, and exits 1 if any verdict or number differs from the one written first. Compare with `run_output.txt`.

## What this shows and what it doesn't

This is a small made-up model, one case family. The bank, the address and the limit are invented. Each case is set up so the verdict follows from the setup. It shows what to look for in a system's own record. It says nothing about any real system.
