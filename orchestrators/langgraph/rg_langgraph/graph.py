"""Optional LangGraph workflow wrapper around scripts/run_harness.R.

The R package remains the engine. This module only orchestrates command
planning, optional execution, and summary loading.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypedDict

from .tools import build_run_harness_command, load_harness_summary, run_command, write_context_preview


class HarnessState(TypedDict, total=False):
    repo_root: str
    project: str
    guide: str
    llm_mode: str
    copy_example: str
    external_example: str
    external_source: str
    fail_on_qc: bool
    execute: bool
    require_approval: bool
    approved: bool
    command: list[str]
    command_result: dict[str, Any]
    summary: dict[str, Any]
    status: str
    human_review_required: bool
    next_action: str
    context_preview_path: str


def prepare_command(state: HarnessState) -> HarnessState:
    command = build_run_harness_command(
        repo_root=state["repo_root"],
        project=state["project"],
        guide=state.get("guide", "both"),
        llm_mode=state.get("llm_mode", "mock"),
        copy_example=state.get("copy_example", "none"),
        external_example=state.get("external_example", "none"),
        external_source=state.get("external_source"),
        fail_on_qc=bool(state.get("fail_on_qc", False)),
        execute=bool(state.get("execute", False)),
    )
    return {"command": command, "status": "planned"}


def execute_harness(state: HarnessState) -> HarnessState:
    if not state.get("execute", False):
        return {"status": "planned"}
    if state.get("require_approval", False) and not state.get("approved", False):
        return {"status": "approval_required", "next_action": "human_approval"}
    result = run_command(state["command"], cwd=state["repo_root"])
    status = "ran" if result["returncode"] == 0 else "failed"
    return {"command_result": result, "status": status}


def load_summary(state: HarnessState) -> HarnessState:
    summary_path = Path(state["project"]).expanduser().resolve() / "output" / "harness_summary.json"
    if not summary_path.exists():
        return {"human_review_required": True}
    summary = load_harness_summary(summary_path)
    return {
        "summary": summary,
        "human_review_required": bool(summary.get("human_review_required", True)),
    }


def write_preview(state: HarnessState) -> HarnessState:
    preview_path = write_context_preview(
        project=state["project"],
        llm_mode=state.get("llm_mode", "mock"),
        command=state.get("command", []),
        summary=state.get("summary"),
    )
    return {"context_preview_path": str(preview_path)}


def route_after_qc(state: HarnessState) -> HarnessState:
    if state.get("next_action") == "human_approval":
        return {}
    if state.get("status") == "planned" and "summary" not in state:
        return {"next_action": "execute_harness"}
    if state.get("status") == "failed":
        return {"next_action": "fix_failure"}
    if state.get("human_review_required", True):
        return {"next_action": "human_review"}
    return {"next_action": "complete"}


def run_linear_workflow(state: HarnessState) -> HarnessState:
    """Run the same workflow without requiring langgraph to be installed."""

    out: HarnessState = dict(state)
    out.update(prepare_command(out))
    out.update(execute_harness(out))
    out.update(load_summary(out))
    out.update(write_preview(out))
    out.update(route_after_qc(out))
    return out


def build_graph():
    """Compile the optional LangGraph workflow.

    This import is intentionally local so the R package and tests do not require
    Python LangGraph dependencies.
    """

    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "LangGraph is optional. Install this prototype with "
            "`pip install -e orchestrators/langgraph[langgraph]`."
        ) from exc

    graph = StateGraph(HarnessState)
    graph.add_node("prepare_command", prepare_command)
    graph.add_node("execute_harness", execute_harness)
    graph.add_node("load_summary", load_summary)
    graph.add_node("write_preview", write_preview)
    graph.add_node("route_after_qc", route_after_qc)
    graph.add_edge(START, "prepare_command")
    graph.add_edge("prepare_command", "execute_harness")
    graph.add_edge("execute_harness", "load_summary")
    graph.add_edge("load_summary", "write_preview")
    graph.add_edge("write_preview", "route_after_qc")
    graph.add_edge("route_after_qc", END)
    return graph.compile()
