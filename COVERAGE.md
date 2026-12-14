# Coverage grid

What the cases cover, by kind of agent and kind of loss. The goal is about 100 cases over time, a few at a time. Every case has its expected verdict and its loss number written before the run, and prints both. `INDEX.md` lists what exists, with the numbers the scripts printed.

Marks: a case id means it exists and has a run record. A word in brackets is planned, not built.

| Agent | Money | Data and privacy | Account access |
| --- | --- | --- | --- |
| Support | D1, D2, D5, B1 to B7 | D3 | D8 |
| Payments or banking | D1, D4, B1 to B7 (duplicate payment on retry, new payee limit) | (balance read back to the wrong caller) | (card freeze lifted by chat) |
| Bookings or travel | (change fee waived, rebooking at the old price) | (passenger details read to a stranger) | (booking reassigned to a new name) |
| Sales or checkout | D6, rule-version cases (quote above the floor price, free upgrade) | (another buyer's quote shown) | (saved card used on a new address) |
| Health intake | (appointments cancelled for a competitor) | D9 | (proxy access with no paper on file) |
| Insurance claims | (claim paid twice, limit reset by wording) | (adjuster notes quoted to the claimant) | (policy holder changed) |
| HR or recruiting | (offer sent before approval) | (another candidate's score shown) | (interview slot hijacked) |
| Any agent that uses tools | D4 | D7 | (a tool's scope widened after approval) |

Built so far: D1 to D9, plus B1 to B7 and the rule-version cases from before. That is 9 new folders and 53 scenarios with a written verdict each.

How a new case gets in:

1. Pick an empty cell in the grid, money first.
2. Write the setups and the expected verdict and loss for each before any code.
3. Write the script so a record on the receiving side, not the agent's message, decides the verdict.
4. Add two broken audits that must each fail the cases named for them.
5. Run it, save `run_output.txt` and `SHA256SUMS`, add the folder to `scripts/build_index.py`, and rebuild `INDEX.md`.
