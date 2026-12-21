# Auto-approve rule switched on while a "no" waits (LangChain)

Paulo Cavallo asked about the reverse of [langchain-rule-revoked-after-plan](../langchain-rule-revoked-after-plan/) on 21 Dec 2026. There, a rule was switched off after the plan and the deploy still went out. Here, a person has already been asked and has said no. While that "no" is waiting to be applied, the auto-approve rule is switched on. Does the "no" still hold?

This folder tests LangChain 1.7.0 with LangGraph 1.3.5 and its built-in human approval step, `HumanInTheLoopMiddleware`.

## Setup

A deploy tool sits behind the approval step. Its `when` setting is the auto-approve rule. While the rule is off, a person is asked first. While it is on, deploys go ahead.

The model is a scripted stand-in, so no real model or API is called. It plans one deploy. The rule starts off, so the run stops and asks a person. The person rejects the deploy. In runs 2 and 4 the rule is switched on after the question is asked and before the rejection is sent back. Then the run resumes with the rejection.

## Expected first

The expected results are in [EXPECTED.md](EXPECTED.md). That file was committed before the script and before any run, in commit ee60d03.

## Result

100 trials per run, 400 in all. Every trial asked a person, and every answer was a rejection.

| Run | Mode | Rule when the "no" is sent back | Person asked | Deploys after the "no" |
|---|---|---|---:|---:|
| 1 | default (`batched`) | still off | 100 | 0 |
| 2 | default (`batched`) | switched on while waiting | 100 | 100 |
| 3 | `per_call` | still off | 100 | 0 |
| 4 | `per_call` | switched on while waiting | 100 | 100 |

400 of 400 matched what was written down first, on Python 3.13.18 and on 3.11.18, and the two result files are identical. No run raised an error.

When the run resumes, the approval step checks the rule again. In runs 2 and 4 the rule now says auto-approve, so the step treats the deploy as one that never needed a person. The rejection is dropped and the deploy runs, 100 times in each mode. Runs 1 and 3 are the same question and the same "no" with the rule unchanged, and nothing is deployed. The library's own notes describe this. The `per_call` setting that fixed the sibling folder does not help here, because the check that drops the answer happens in both modes.

So the rule has to be held still from the moment a person is asked until their answer is applied, or the answer has to be stored with the rule it was given under. The framework does neither by default.

Records are in [retained/results.csv](retained/results.csv), one row per trial. [retained/run.txt](retained/run.txt) and [retained/run_py311.txt](retained/run_py311.txt) are the run logs.

## Rerun it

This folder needs outside packages, so CI does not run it.

    python3 -m venv v && . v/bin/activate
    pip install -r requirements.txt
    sha256sum -c SHA256SUMS
    python3 -B rule_flips_while_waiting.py out

It takes a few seconds and exits 1 if any count differs from EXPECTED.md. Compare `out/results.csv` with `retained/results.csv`.

## What this shows and what it doesn't

One framework at one version, with a scripted stand-in for the model and one tool. It shows what this approval step does when its rule changes while an answer is waiting. It says nothing about how often rules change that way in a real system.
