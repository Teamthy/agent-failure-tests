# Contributing

Thank you for helping. The easiest way is to ask for a case, or to report a case that gives the wrong answer.

## Ask for a case

Open a [case request](https://github.com/Teamthy/agent-failure-tests/issues/new?template=case-request.yml). Say what kind of agent it is, what goes wrong, and what the correct outcome should be. Use invented customers and invented money.

## Report a wrong verdict or a wrong number

Open an issue with the folder, the case id (for example `D1 C4`), what the script printed, and what you think it should print.

## Add a case

A new case family goes in `<category>/<dN-short-name>/` and needs all of these:

1. `EXPECTED.md` with the expected verdict and the expected loss for each scenario. Commit it **before** the script, in its own commit, so git history shows the order. Name that commit in the folder's README.
2. One Python script that uses only the standard library, needs no network and no API key, and runs on Python 3.9 to 3.13. It prints the same output on every run. If it uses threads or a clock, print only the lines that do not change.
3. A scene line for each scenario that opens on the loss and has no dates or times.
4. Two deliberately weak checkers that must fail the cases they cannot see, so the real checker is shown to be doing the work.
5. `run_output.txt` (the script's output) and `SHA256SUMS` (`sha256sum` of the script and its output).
6. A `README.md` in plain language.
7. A row in `scripts/build_index.py`, with the closest OWASP LLM category if the default for its kind of loss is wrong, and its id added to one line of `AGENTIC_BY_ID` for the OWASP agentic category. Then run `python3 scripts/build_index.py` to rebuild `INDEX.md` and `INDEX.json`.

Before you open a pull request:

```bash
python3 scripts/run_all.py
python3 scripts/build_index.py --check
python3 scripts/check_catalog.py
```

`check_catalog.py` reads the folder against the list above and tells you which point is not met. CI runs the same three commands on Python 3.9, 3.10, 3.11, 3.12 and 3.13.

Merge with a merge commit, not a squash or a rebase. A squash or a rebase gives the `EXPECTED.md` commit a new hash, the hash in the README stops pointing at anything, and `check_catalog.py` fails.

## Add an agent run

An agent run gives one case's system to a real model as tools. The steps are in [agent-runs/README.md](agent-runs/README.md). `EXPECTED.md` comes first here too. If the case has a `System` with an `act()` method, write a SPEC for `agent-runs/templated.py`; its docstring lists every field. Before you open a pull request:

```bash
python3 agent-runs/harness.py --selftest
```

Do not commit a run record unless you ran it yourself against a model you are allowed to test. Name the model in the record.

## Rules for the repo

- Report real results only. Never edit a number to make it look better.
- Never put real customer data, real keys or real company names in a case.
- One case on a small made-up model is a sample. Say so, and do not claim more.
- Be kind and specific. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
