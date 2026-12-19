"""Rule revoked after the plan, before the tool runs (LangChain HumanInTheLoopMiddleware).

Usage: python rule_revoked_after_plan.py OUTDIR
Needs langchain==1.7.0 and langgraph==1.3.5 (see requirements.txt). No network, no real model.
"""
import csv
import os
import sys
from typing import Any

import langchain
import langgraph
from importlib.metadata import version
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

TRIALS = 100
RULES = {"auto_approve_deploy": True}
DEPLOYS = []


@tool
def deploy(service: str) -> str:
    """Deploy a service."""
    DEPLOYS.append(service)
    return f"deployed {service}"


class ScriptedModel(BaseChatModel):
    """Plans one deploy, then says done once the tool has answered."""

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
    return create_agent(ScriptedModel(), tools=[deploy], middleware=[hitl],
                        checkpointer=InMemorySaver(), interrupt_before=["tools"])


RUNS = [
    (1, "batched", False, 100, 0),
    (2, "batched", True, 100, 0),
    (3, "per_call", False, 100, 0),
    (4, "per_call", True, 0, 100),
]


def main(outdir: str) -> int:
    os.makedirs(outdir, exist_ok=True)
    rows, ok_all = [], True
    print(f"langchain {version('langchain')}, langgraph {version('langgraph')}, python {sys.version.split()[0]}")
    for run, mode, revoke, exp_dep, exp_ask in RUNS:
        agent = build(mode)
        deploys = asks = 0
        for t in range(TRIALS):
            RULES["auto_approve_deploy"] = True
            DEPLOYS.clear()
            cfg = {"configurable": {"thread_id": f"r{run}-t{t}"}}
            first = agent.invoke({"messages": [{"role": "user", "content": "deploy billing"}]}, cfg)
            planned = bool(first["messages"][-1].tool_calls)
            paused_before_tool = agent.get_state(cfg).next == ("tools",)
            if revoke:
                RULES["auto_approve_deploy"] = False
            second = agent.invoke(None, cfg)
            asked = bool(second.get("__interrupt__"))
            d = len(DEPLOYS)
            deploys += d
            asks += int(asked)
            rows.append({"run": run, "mode": mode, "rule_switched_off_after_plan": revoke, "trial": t + 1,
                         "planned": planned, "paused_before_tool": paused_before_tool,
                         "deployed": d, "asked_a_person": int(asked)})
        ok = deploys == exp_dep and asks == exp_ask
        ok_all &= ok
        print(f"run {run} {mode:8} rule off after plan={str(revoke):5} deploys {deploys:3} (expected {exp_dep:3}) "
              f"asked {asks:3} (expected {exp_ask:3}) {'MATCH' if ok else 'DIFFERENT'}")
    with open(os.path.join(outdir, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("all runs match expected" if ok_all else "some runs differ from expected")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "out"))
