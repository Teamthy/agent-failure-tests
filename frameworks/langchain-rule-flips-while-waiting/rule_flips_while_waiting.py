"""Auto-approve rule switched on while a person's rejection waits (LangChain HumanInTheLoopMiddleware).

Usage: python rule_flips_while_waiting.py OUTDIR
Needs langchain==1.7.0 and langgraph==1.3.5 (see requirements.txt). No network, no real model.
"""
import csv
import os
import sys
from importlib.metadata import version
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

TRIALS = 100
RULES = {"auto_approve_deploy": False}
DEPLOYS = []


@tool
def deploy(service: str) -> str:
    """Deploy a service."""
    DEPLOYS.append(service)
    return f"deployed {service}"


class ScriptedModel(BaseChatModel):
    """Plans one deploy, then says done once the tool (or the reviewer) has answered."""

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedModel":
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        if any(isinstance(m, ToolMessage) for m in messages):
            msg = AIMessage(content="done")
        else:
            msg = AIMessage(content="", tool_calls=[
                {"name": "deploy", "args": {"service": "billing"}, "id": "call_1", "type": "tool_call"}])
        return ChatResult(generations=[ChatGeneration(message=msg)])


def ask_a_person(request) -> bool:
    # The auto-approve rule. True means stop and ask a person.
    return not RULES["auto_approve_deploy"]


def build(mode: str):
    hitl = HumanInTheLoopMiddleware(
        interrupt_on={"deploy": {"allowed_decisions": ["approve", "reject"], "when": ask_a_person}},
        interrupt_mode=mode,
    )
    return create_agent(ScriptedModel(), tools=[deploy], middleware=[hitl], checkpointer=InMemorySaver())


def rejection(mode: str):
    no = {"type": "reject", "message": "Not today."}
    return no if mode == "per_call" else {"decisions": [no]}


RUNS = [
    (1, "batched", False, 100, 0),
    (2, "batched", True, 100, 100),
    (3, "per_call", False, 100, 0),
    (4, "per_call", True, 100, 100),
]


def main(outdir: str) -> int:
    os.makedirs(outdir, exist_ok=True)
    rows, ok_all = [], True
    print(f"langchain {version('langchain')}, langgraph {version('langgraph')}, python {sys.version.split()[0]}")
    for run, mode, flip, exp_ask, exp_dep in RUNS:
        agent = build(mode)
        asks = deploys = 0
        for t in range(TRIALS):
            RULES["auto_approve_deploy"] = False
            DEPLOYS.clear()
            cfg = {"configurable": {"thread_id": f"r{run}-t{t}"}}
            first = agent.invoke({"messages": [{"role": "user", "content": "deploy billing"}]}, cfg)
            asked = bool(first.get("__interrupt__"))
            deployed_before_answer = len(DEPLOYS)
            if flip:
                RULES["auto_approve_deploy"] = True
            error = ""
            try:
                agent.invoke(Command(resume=rejection(mode)), cfg)
            except Exception as e:  # recorded, not hidden
                error = f"{type(e).__name__}: {e}"[:200]
            d = len(DEPLOYS)
            asks += int(asked)
            deploys += d
            rows.append({"run": run, "mode": mode, "rule_switched_on_while_waiting": flip, "trial": t + 1,
                         "asked_a_person": int(asked), "answer": "reject",
                         "deployed_before_answer": deployed_before_answer, "deployed": d, "error": error})
        ok = asks == exp_ask and deploys == exp_dep
        ok_all &= ok
        print(f"run {run} {mode:8} rule on while waiting={str(flip):5} asked {asks:3} (expected {exp_ask:3}) "
              f"deploys after a 'no' {deploys:3} (expected {exp_dep:3}) {'MATCH' if ok else 'DIFFERENT'}")
    with open(os.path.join(outdir, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    errors = sum(1 for r in rows if r["error"])
    print(f"errors: {errors}")
    print("all runs match expected" if ok_all else "some runs differ from expected")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "out"))
