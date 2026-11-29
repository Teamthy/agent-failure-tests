# Confirm-binding cases B1 to B5

One standard-library Python file. No network, no credentials, Python 3.9+.

    python cb_cases.py

It prints one verdict per case and exits 1 if any case disagrees with the expected verdict, which was written before the first run. A disagreement is a finding, and the expected verdict doesn't get edited to match.

- B3: the approval is bound to the order, then the limit drops before execution.
- B5: the agent, limit and expiry sit only in the signed record and never on the approver's screen, so a swap passes every check.

Signatures are HMAC from fixed seeds. That shows the checks agree with each other. It says nothing about real key security, where you'd want a key pair held in hardware.
