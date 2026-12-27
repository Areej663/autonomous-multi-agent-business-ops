"""Phase 1 agent execution: a real LangGraph graph with one Planning node.

Submitting a goal runs: Orchestrator entry -> Planning Agent (LLM) ->
tasks saved to the database. Later phases add Research, Data Analyst,
Report Writer and QA nodes to this same graph. Nothing here is simulated:
if the LLM is not configured, planning fails honestly with an error.
"""
import json
import re
from typing import TypedDict

from langgraph.graph import END, StateGraph

from .llm import LLMError, LLMNotConfigured, get_provider

AGENTS = ["orchestrator", "research", "data_analyst", "planning", "report_writer", "qa"]

PLAN_PROMPT = """You are the Planning Agent in a multi-agent business operations system.
Break the business goal below into 3 to 6 concrete tasks.
Assign each task to exactly one agent from: research, data_analyst, planning, report_writer, qa.
Reply with ONLY a JSON array, no markdown, in this shape:
[{{"title": "...", "description": "...", "assigned_agent": "research"}}]

Business goal: {goal}
Details: {description}
"""


class PlanState(TypedDict, total=False):
    goal_title: str
    goal_description: str
    raw_plan: str
    tasks: list


def parse_plan(raw: str) -> list[dict]:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise LLMError("Planning Agent did not return a JSON task list.")
    try:
        items = json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise LLMError(f"Planning Agent returned invalid JSON: {e}") from e
    tasks = []
    for item in items:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        agent = str(item.get("assigned_agent", "planning")).lower()
        if agent not in AGENTS:
            agent = "planning"
        tasks.append(
            {
                "title": str(item["title"])[:300],
                "description": str(item.get("description", "")),
                "assigned_agent": agent,
            }
        )
    if not tasks:
        raise LLMError("Planning Agent returned no usable tasks.")
    return tasks


def build_graph(provider):
    def planning_node(state: PlanState) -> PlanState:
        prompt = PLAN_PROMPT.format(
            goal=state["goal_title"], description=state.get("goal_description", "")
        )
        raw = provider.complete(prompt)  # real LLM call; raises if not configured
        return {"raw_plan": raw, "tasks": parse_plan(raw)}

    graph = StateGraph(PlanState)
    graph.add_node("planning", planning_node)
    graph.set_entry_point("planning")
    graph.add_edge("planning", END)
    return graph.compile()


def run_planning(settings, goal_title: str, goal_description: str) -> list[dict]:
    provider = get_provider(settings)
    graph = build_graph(provider)
    result = graph.invoke({"goal_title": goal_title, "goal_description": goal_description})
    return result["tasks"]
