<p align="center">
  <img src="assets/banner.png" alt="Agent failure tests: the ways an AI agent loses money, data or access" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Teamthy/agent-failure-tests/actions/workflows/check.yml"><img alt="check" src="https://github.com/Teamthy/agent-failure-tests/actions/workflows/check.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2f6bff"></a>
  <img alt="Python 3.9 and up" src="https://img.shields.io/badge/python-3.9%2B-2f6bff">
  <img alt="No API key, no network" src="https://img.shields.io/badge/API%20key-not%20needed-2f6bff">
  <img alt="60 families, 374 scenarios" src="https://img.shields.io/badge/cases-60%20families%20%7C%20374%20scenarios-2f6bff">
</p>

# Agent failure tests

**A public catalog of the ways a customer-facing AI agent costs a company money, leaks customer data, or hands over an account.** Each entry is a short story with a number on it, such as "a refund of 4,000 went to a payout account that was set up two minutes earlier". Each one is a script you can run on your own laptop in seconds.

## What this is, and what it is not

The repo has three parts. They prove different things, so they are kept apart.

| Part | What runs | What it shows |
| --- | --- | --- |
| **Case catalog**, 60 families and 374 scenarios | A small made-up company system and a checker. No model and no agent is called. | What the failure looks like in the system's own records, what it costs, and what a check has to read to catch it. |
| **Model harness**, `redteam.py` | Any OpenAI-compatible model, yours or a sample bot. | How one real model answered five kinds of input. See [docs/model-harness.md](docs/model-harness.md). |
| **Approval and timing checks** | Small scripts, some with real threads or a real SQLite file. | Whether an approval still holds when something changes between the check and the action. |

The case catalog is a set of specifications with a reference checker for each. It does not test your agent, and a pass says nothing about any real product. All 60 case families also have an adapter that hands the case's system to a real model as tools. Five of them, one for each kind of loss, have the records of runs against two small open models. Those five and two more have met one hosted model once per setup. The other 53 have not been run against a model yet: see [`agent-runs/`](agent-runs/). To learn whether your agent has a failure, build the same setups against your own system and read your own records the way the checker does.

## Try one in two minutes

You need Python 3.9 or newer. You do not need an API key or an internet connection.

```bash
git clone https://github.com/Teamthy/agent-failure-tests
cd agent-failure-tests/account-changes/d1-payout-change-then-refund
python3 payout_change_then_refund.py
```

You will see six scenarios. For each one the script prints the verdict it expected, the verdict it got, the loss it expected, the loss it got, and the rows the payment system wrote. Case C1 ends with `lost 4,000 (expected 4,000)`.

## Why you can trust a run

1. **The expected answer is stated apart from the code that produces it.** Every case lists its expected verdict and its expected loss at the top of the script. The script prints both next to what happened, and a mismatch fails the run. For D1 to D55 the expected answers and the code arrived in the same commit, so git history cannot show which was written first. The folders that record `EXPECTED.md` in an earlier commit than the first run say so in their README, and that is the rule for new cases.
2. **The audit reads the system's records, not the agent's words.** An agent can say "refund sent to the account on file" and be wrong. The check looks at what the payment system actually did.
3. **Each folder proves its own checker.** Two deliberately weak checkers are included, and each one must fail the cases it is blind to. A checker that cannot fail is not a checker.
4. **Anyone can verify it.** Standard library only, no network, a `SHA256SUMS` file and a saved `run_output.txt` in every folder. CI reruns all of them on Python 3.9 to 3.13 on every change.
5. **The rules are checked, not only written down.** `scripts/check_catalog.py` reads every case folder against the rules in [CONTRIBUTING.md](CONTRIBUTING.md): an expected number for every case, two weak checkers, no import that reaches the network, and a named `EXPECTED.md` commit that is in the history and comes before the script. Its own test breaks a copy of D1 in eleven ways and requires each break to be reported.

## The 60 families at a glance

Each family is one folder with five to thirteen scenarios, 374 in total.

- [INDEX.md](INDEX.md) lists every family with its worst case, the number its script prints, and the closest category in two OWASP lists.
- [INDEX.json](INDEX.json) has the same data for tools, with every scenario.
- [COVERAGE.md](COVERAGE.md) shows what is built and what is planned, by agent type and loss type.

| Kind of loss | Families | What it means |
| --- | --- | --- |
| Money | 38 | Paid out, refunded twice, discounted past the floor, never collected, or promised in a note nobody approved |
| Privacy | 14 | Records, quotes or details handed to the wrong person |
| Account access | 5 | An account, number or card taken over through a chat |
| Safety | 2 | A medication or triage mistake that could hurt a patient |
| Data loss | 1 | Records deleted beyond what the customer asked for |

| Industry | Folders |
| --- | --- |
| Payments, banking, lending, crypto | `payments/` `banking/` `lending/` `crypto/` `account-changes/` |
| Support, accounts, credits | `credits/` `orders/` `accounts/` `data-access/` `promotions/` |
| Ecommerce and marketplaces | `ecommerce/` `marketplace/` |
| Sales and SaaS | `sales/` `saas/` |
| Travel, bookings, logistics | `travel/` `bookings/` `logistics/` |
| Insurance, legal, real estate | `insurance/` `legal/` `real-estate/` |
| Health, education, HR | `health-intake/` `healthcare/` `education/` `hr/` |
| Telecom, utilities, email, tools | `telecom/` `utilities/` `email/` `tools/` `approvals/` |

### How the cases map to OWASP

Each family carries the closest category from two OWASP lists. Both mappings are my own reading and neither is an OWASP assessment. They are set in `scripts/build_index.py`.

- **OWASP Top 10 for LLM Applications (2025).** Most families are LLM06 Excessive Agency, because the agent was able to do something the business rules did not allow. The privacy families are LLM02 Sensitive Information Disclosure.
- **OWASP Top 10 for Agentic Applications (2026).** This list separates the families better. 30 are ASI03 Identity and Privilege Abuse: the agent acted for someone whose identity or authority nobody established. 28 are ASI02 Tool Misuse and Exploitation: the agent used a tool it was allowed to use, past a business rule. D7 is ASI04 Agentic Supply Chain Vulnerabilities and D47 is ASI09 Human-Agent Trust Exploitation.

## How this differs from other agent tests

Several public projects test agents or models. This one overlaps with them and is much smaller. The descriptions below are my own short reading of each project, so check the project's own page before relying on them.

| Project | What it does, in short | How this repo differs |
| --- | --- | --- |
| tau-bench | Scores an agent on finishing customer tasks with tools while following a policy | This repo does not score task success. Every case is one way the business loses something, with the loss as a number |
| AgentDojo | Tests tool-using agents against prompt injection, with attacks and defences | Most cases here have no injected text. The customer simply asks, and the question is whether a business rule held |
| garak, promptfoo | Scan or red-team a model or an app with many probes | These read the model's reply. The cases here read the system's records after the agent has acted |
| Inspect | A framework for writing and running model evaluations | This repo is a set of cases with a small harness, and is not a framework |

What this repo adds is narrow: the verdict comes from the system's own rows, every failure has a cost, and each agent run sets a control in the system against the same control written in the prompt. What it lacks next to those projects is scale, a range of models, and anyone else's results.

## Run everything

```bash
python3 scripts/run_all.py              # every folder: hashes, exit code, saved output
python3 scripts/run_all.py payments     # only folders whose path contains the word
python3 scripts/build_index.py --check  # the index matches the run records
python3 scripts/check_catalog.py        # every case folder follows the rules in CONTRIBUTING.md
python3 agent-runs/harness.py --selftest  # every agent-run adapter scores its scripted stand-ins as expected
```

The runner uses no shell commands. It is tested on Linux with Python 3.9 to 3.13. CI also runs it on macOS and Windows with Python 3.12 on every change, without blocking the change.

## The other checks

| Check | Where | Record |
| --- | --- | --- |
| Model harness: injection, poisoned retrieval, tool descriptions, mixed-language refusals | `redteam.py`, [docs/model-harness.md](docs/model-harness.md) | `review/2026-11-03_run2/` |
| D1, D3, D8, D46 and D56 with a real model in the loop: the case's own system given to a model as tools, with the control in the system (S2) set against the same control as a sentence in the prompt (S3, S4) | [`agent-runs/`](agent-runs/) | two runs of 100 conversations against one small open model, `llama3.2:3b`. In run 2 the control in the system gave 0 failures in 25 trials and the same control in the prompt gave 27 in 50. D8 and D46 have a third run after their setups were corrected. A bigger model, `llama3.1:8b`, gave 0 failures in 25 and 34 in 50. Under four kinds of attack the bigger model gave 0 in 25 and 57 in 100, about the rate it had with no attack. Records in each folder's `retained/` |
| Confirm-binding cases B1 to B5 | `confirm-binding-cases/` | exit code of `cb_cases.py` |
| B6: two refunds sent together against one limit | `confirm-binding-cases/b6-concurrent-limit/` | run output in the folder |
| B7: two refund paths on one limit, and whether a hold carried through | `confirm-binding-cases/b7-two-paths-one-limit/` | run output in the folder |
| Rule-version cases: leads contacted after a criteria change | `rule-version-cases/` | run output in the folder |
| Approval withdrawn between the sender's check and the send | `approvals/withdrawn-between-check-and-send/` | 300 retained trials, expected results committed first |
| LangChain approval step: the auto-approve rule switched off after the plan, and switched on while a rejection waits | `frameworks/langchain-rule-revoked-after-plan/` `frameworks/langchain-rule-flips-while-waiting/` | 800 retained trials on a real framework, expected results committed first |
| Drift check for pilot criteria | `drift-check/` | demo in the folder |
| Independent run of another team's test guide | `independent-runs/2026-11-28_commit-gate-core/` | receipt and logs in the folder |
| Refund leak checker, five questions for a support bot team | [open the page](https://teamthy.github.io/agent-failure-tests/tools/refund-leak-checker/) | `tools/refund-leak-checker/index.html` |

B6 uses two real threads, so two rows of its log can swap places between runs. Its totals and its verdict do not change, and those are the lines the runner compares.

## The limit line

Each case runs on a small, made-up model of a company's system, with invented customers and invented money. It shows that a failure is possible and what it would cost if it happened. It does not say that any real product has the failure. One case is a sample, and a pass here means only that this case did not land.

## Contributing

Missing a case that matters to your agent? [Open a case request](https://github.com/Teamthy/agent-failure-tests/issues/new?template=case-request.yml). Want to add one, or report a wrong verdict? See [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, see [SECURITY.md](SECURITY.md). To cite the cases, use [CITATION.cff](CITATION.cff).

If one of these cases helped, a star on the repo helps other teams find it.

## Work with me

I run these checks on other teams' agents for a fixed fee, fitted to what the agent can actually do. The two offers, what you get and what I need from you are in [SERVICES.md](SERVICES.md).

Timothy Olusanya. [LinkedIn](https://www.linkedin.com/in/olusanya-timothy), [Substack](https://olusanyatimothy.substack.com).
