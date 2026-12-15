from typing import Any, TypedDict
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session
from agents.discovery_agent import discovery_agent
from agents.notification_agent import notification_agent
from agents.resume_agent import resume_agent
from agents.sheets_agent import sheets_agent
from core.logger import setup_logger

logger = setup_logger("orchestrator")


class PipelineState(TypedDict, total=False):
    db: Session
    sync_sheets_first: bool
    run_discovery: bool
    max_days: int
    profile_loaded: bool
    sheets_import: dict[str, Any]
    discovery_result: dict[str, Any]
    sheets_push: dict[str, Any]
    report: dict[str, Any]


def node_load_profile(state: PipelineState) -> PipelineState:
    resume_agent.load_profile()
    return {"profile_loaded": True}


def node_sync_from_sheets(state: PipelineState) -> PipelineState:
    if not state.get("sync_sheets_first", True):
        return {"sheets_import": {"skipped": True}}
    db = state["db"]
    res = sheets_agent.import_applications_to_db(db)
    return {"sheets_import": res}


def node_discover_and_match(state: PipelineState) -> PipelineState:
    if not state.get("run_discovery", True):
        return {"discovery_result": {"skipped": True}}
    db = state["db"]
    res = discovery_agent.discover_and_store(db, max_days=state.get("max_days", 15))
    return {"discovery_result": res}


def node_sync_to_sheets(state: PipelineState) -> PipelineState:
    db = state["db"]
    res = sheets_agent.sync_unsynced_jobs_to_sheet(db)
    return {"sheets_push": res}


def node_notify(state: PipelineState) -> PipelineState:
    db = state["db"]
    rep = notification_agent.dispatch_daily_report(db)
    return {"report": rep["report"]}


def build_pipeline_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("load_profile", node_load_profile)
    graph.add_node("sync_from_sheets", node_sync_from_sheets)
    graph.add_node("discover_and_match", node_discover_and_match)
    graph.add_node("sync_to_sheets", node_sync_to_sheets)
    graph.add_node("notify", node_notify)

    graph.set_entry_point("load_profile")
    graph.add_edge("load_profile", "sync_from_sheets")
    graph.add_edge("sync_from_sheets", "discover_and_match")
    graph.add_edge("discover_and_match", "sync_to_sheets")
    graph.add_edge("sync_to_sheets", "notify")
    graph.add_edge("notify", END)
    return graph.compile()


pipeline_graph = build_pipeline_graph()


def run_full_pipeline(
    db: Session,
    sync_sheets_first: bool = True,
    run_discovery: bool = True,
    max_days: int = 15,
) -> dict[str, Any]:
    out = pipeline_graph.invoke({
        "db": db,
        "sync_sheets_first": sync_sheets_first,
        "run_discovery": run_discovery,
        "max_days": max_days,
    })
    return {
        "profile_loaded": out.get("profile_loaded"),
        "sheets_import": out.get("sheets_import"),
        "discovery_result": out.get("discovery_result"),
        "sheets_push": out.get("sheets_push"),
        "summary": (out.get("report") or {}).get("summary"),
    }
