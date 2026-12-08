# Rule-version cases

What should happen to leads when the approval criteria change? This is a small synthetic model. The leads and scores are invented, and it needs only Python and the standard library.

It runs two cases, plus a control:

1. A lead that was already contacted keeps its outcome after the criteria change.
2. A lead that was approved but not yet contacted is rechecked under the new rule before it goes out. Two leads are used, so you can see the recheck is not a blanket hold: one fails the new rule and is held, one still passes and is allowed.
3. Control: the held lead, checked under the old rule, goes out. So the hold comes from the rule change.

Every decision is logged with the rule version that made it and one of three actions: `kept`, `revalidated-allowed` or `revalidated-held`.

## Run it, about a minute

```
sha256sum -c SHA256SUMS
python3 rule_version_cases.py
```

Expect four lines of JSON and `all cases match expected: True`, exit code 0. Compare with `run_output.txt`.

## What this shows and what it doesn't

The script is about forty lines and checks the logic written in it. It shows what an approval log should record. It says nothing about any real system. The rule versions (a minimum score of 60, then 70) and the three leads are made up.
