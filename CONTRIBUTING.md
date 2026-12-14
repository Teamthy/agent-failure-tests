# Contributing

Thank you for helping. The easiest way is to ask for a case, or to report a case that gives the wrong answer.

## Ask for a case

Open a [case request](https://github.com/Teamthy/agent-failure-tests/issues/new?template=case-request.yml). Say what kind of agent it is, what goes wrong, and what the correct outcome should be. Use invented customers and invented money.

## Report a wrong verdict or a wrong number

Open an issue with the folder, the case id (for example `D1 C4`), what the script printed, and what you think it should print.

## Add a case

A new case family goes in `<category>/<dN-short-name>/` and needs all of these:

1. The expected verdict and the expected loss for each scenario, written **before** the code that produces them.
2. One Python script that uses only the standard library, needs no network and no API key, and runs on Python 3.9 or newer. Test it on 3.11 as well.
3. A scene line for each scenario that opens on the loss and has no dates or times.
4. Two deliberately weak checkers that must fail the cases they cannot see, so the real checker is shown to be doing the work.
5. `run_output.txt` (the script's output) and `SHA256SUMS` (`sha256sum` of the script and its output).
6. A `README.md` in plain language.
7. A row in `scripts/build_index.py`. Then run `python3 scripts/build_index.py` to rebuild `INDEX.md` and `INDEX.json`.

Before you open a pull request:

```bash
for d in */d[0-9]*/; do ( cd "$d" && sha256sum -c SHA256SUMS && python3 "$(ls *.py)" | diff - run_output.txt ); done
python3 scripts/build_index.py --check
```

## Rules for the repo

- Report real results only. Never edit a number to make it look better.
- Never put real customer data, real keys or real company names in a case.
- One case on a small made-up model is a sample. Say so, and do not claim more.
