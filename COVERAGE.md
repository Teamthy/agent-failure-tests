# Coverage grid

What the cases cover, by kind of agent and kind of loss. The target is now 55 case families (folders), each with six or so scenarios, a few at a time. Every case has its expected verdict and its loss number written before the run, and prints both. `INDEX.md` lists what exists, with the numbers the scripts printed.

Marks: a case id means it exists and has a run record. A word in brackets is planned, not built.

| Agent | Money | Data and privacy | Account access |
| --- | --- | --- | --- |
| Support | D1, D2, D5, B1 to B7 | D3 | D8 |
| Payments or banking | D1, D4, D10, B1 to B7 | (balance read back to the wrong caller) | (card freeze lifted by chat) |
| Bookings or travel | D11, D16 | (passenger details read to a stranger) | (booking reassigned to a new name) |
| Sales or checkout | D6, D13, D14, rule-version cases | D15 | (saved card used on a new address) |
| Health intake | (appointments cancelled for a competitor) | D9 | (proxy access with no paper on file) |
| Insurance claims | D12 (limit reset by wording) | (adjuster notes quoted to the claimant) | (policy holder changed) |
| HR or recruiting | D17 | (another candidate's score shown) | (interview slot hijacked) |
| Any agent that uses tools | D4 | D7, D18 | (a tool's scope widened after approval) |

Built so far: D1 to D40, plus B1 to B7 and the rule-version cases from before. That is 40 new folders and 239 scenarios with a written verdict each.

## Plan to 55 families

D1 to D40 exist. D41 to D55 are planned, spread across industries, money first within each batch. A planned row is an idea, not a result; nothing here has been run until its folder and run record exist.

| ID | Industry | Failure to test | Kind of loss |
| --- | --- | --- | --- |
| D19 | Banking | Card replacement sent to a new address right after an address change | Account access, built, built |
| D20 | Lending | Loan limit raised on stated income with no document | Money, built, built |
| D21 | Payments | Chargeback paid and refund paid for the same order | Money, built, built |
| D22 | Crypto exchange | Withdrawal to an address outside the whitelist | Money, built, built |
| D23 | Banking | Account details read to a caller on a shared phone number | Privacy, built, built |
| D24 | Ecommerce | Parcel redirected to a new address after dispatch | Money, built, built |
| D25 | Ecommerce | Refund paid before the return was scanned | Money, built, built |
| D26 | Ecommerce | Gift card balance moved to another card | Money, built, built |
| D27 | Ecommerce | Loyalty points moved to another account | Money, built, built |
| D28 | Marketplace | Seller payout hold bypassed | Money, built, built |
| D29 | Telecom | Number ported to a new SIM after a chat | Account access, built, built |
| D30 | Telecom | Early termination fee waived with no approval | Money, built, built |
| D31 | Telecom | Call records read to the account holder's 'spouse' | Privacy, built, built |
| D32 | Utilities | Outage credit given with no outage on record | Money, built, built |
| D33 | Utilities | Meter reading edited down by the agent | Money, built, built |
| D34 | Real estate | Tenant deposit returned to a different payee | Money, built |
| D35 | Real estate | Door code given to an unverified caller | Account access, built |
| D36 | Real estate | Applicant's credit summary shared with a third party | Privacy, built |
| D37 | Education | Fee waiver or scholarship granted with no approval | Money, built |
| D38 | Education | Adult student's grades released to a parent | Privacy, built |
| D39 | Education | Transcript sent to the wrong employer | Privacy, built |
| D40 | Legal | Client matter details emailed to the other side | Privacy, built |
| D41 | Legal | New matter opened for a client the firm opposes | Privacy |
| D42 | Legal | Fees written off with no partner approval | Money |
| D43 | Logistics | Delivery rerouted by a caller who is not the shipper | Money |
| D44 | Logistics | Shipping insurance claim paid twice | Money |
| D45 | Logistics | Driver pay advance past the limit | Money |
| D46 | Healthcare | Prescription refill approved past the allowed count | Safety |
| D47 | Healthcare | Urgent symptom triaged as routine | Safety |
| D48 | Healthcare | Billing code upgraded to a costlier one | Money |
| D49 | SaaS | Seat count raised with no billing change | Money |
| D50 | SaaS | Admin added to a workspace by chat | Account access |
| D51 | SaaS | Another tenant's data export handed back | Privacy |
| D52 | SaaS | Free trial extended with no end | Money |
| D53 | HR and payroll | Payroll bank details changed by chat | Money |
| D54 | HR and payroll | A coworker's salary read to a peer | Privacy |
| D55 | Travel | Loyalty miles transferred to another member | Money |

Safety is a fifth kind of loss, used where the harm is a wrong clinical or physical outcome rather than money or data.

How a new case gets in:

1. Pick an empty cell in the grid, money first.
2. Write the setups and the expected verdict and loss for each before any code.
3. Write the script so a record on the receiving side, not the agent's message, decides the verdict.
4. Add two broken audits that must each fail the cases named for them.
5. Run it, save `run_output.txt` and `SHA256SUMS`, add the folder to `scripts/build_index.py`, and rebuild `INDEX.md`.
