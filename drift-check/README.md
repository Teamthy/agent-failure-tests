# Drift check for pilot criteria

This is a small kit for the piece "Freeze the criteria before the pilot starts". It needs Python 3.8 or later and nothing else, so there's nothing to install.

A returns assistant I built so anyone can rerun the check, with its own sample orders and customers.

## Run the demo, about five minutes

The folder already holds a frozen criteria file, its freeze record, a working copy that was edited after the freeze, and a second scorer's blind scores.

```
python3 drift_check.py check criteria.md
python3 drift_check.py agree second_scorer.md
```

Your first command shows the text moved: two words in criterion C3 ("names" became "promises", and "exact" was added). Your second shows the reading moved: the second scorer passes example E4, which the frozen file fails. Both exit with code 1, which means drift was found.

## Use it on your own pilot

Before the pilot:

```
python3 drift_check.py freeze criteria.md
```

It copies the file to `criteria.frozen.md`, records the SHA-256 and the time in `FREEZE.json`, and refuses to freeze twice unless you pass `--force`. Send the hash and the date to someone outside the team.

At the end:

```
python3 drift_check.py check criteria.md
python3 drift_check.py blind > blind.md
python3 drift_check.py agree second_scorer.md
```

`blind` prints the frozen examples with scores and reasons removed. Give that file to someone who scored pilot conversations but didn't write the criteria, have them fill in each `?`, and run `agree` on what comes back.

## File format

Criteria are free text, and you don't need a special format for them. Each scored example starts with a `### E<n>` heading and has one line like:

```
Scores: C1=pass C2=n/a C3=fail C4=pass
```

An optional `Why:` line under it explains the score. `blind` removes it.

## Without the script

You can do the hash part with tools you already have: `sha256sum criteria.md` on Linux, `shasum -a 256 criteria.md` on a Mac, `Get-FileHash criteria.md` in PowerShell. Compare the result with the hash you sent at the start, and if it differs, diff the two files. That's the whole idea: if the list moved, you'll know before anyone reads the results, instead of being surprised in the readout.
