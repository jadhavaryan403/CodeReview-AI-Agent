import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from app.services.context_builder import build_context
from app.services.redact import redact
from app.services.static_analysis import analyze, has_nested_loop
from app.utils.diff import parse_patch

PENALTY = {"critical": 25, "high": 15, "medium": 7, "low": 3, "info": 0}
SENSITIVE = re.compile(r"(?i)auth|password|token|sql|execute|open\(|subprocess|request")


class State(TypedDict, total=False):
    title: str
    files: list[dict]
    contexts: list[str]
    added: dict
    agents: list[str]
    findings: Annotated[list, operator.add]
    errors: Annotated[list, operator.add]
    report: dict


def prepare(state: State):
    contexts, added, static, errors = [], {}, [], []
    for f in state["files"]:
        if f["source_code"] is None or not f["patch"]:
            if f["note"] or f["status"] == "removed":
                errors.append(f"{f['file_path']}: {f['note'] or 'deleted, not analyzed'}")
            continue
        path, lines = f["file_path"], parse_patch(f["patch"])["added"]
        added[path] = lines
        text, cut = build_context(f["source_code"], lines)
        if cut:
            errors.append(f"{path}: context truncated")
        contexts.append(f"PR: {redact(state['title'])}\nFile: {path}\n"
                        f"Changed lines: {lines}\nDiff:\n{redact(f['patch'])[:4000]}\n"
                        f"Code:\n{text}")
        try:
            static += analyze(path, f["source_code"], lines)
        except Exception:
            errors.append(f"{path}: static analysis failed")
    return {"contexts": contexts, "added": added, "findings": static, "errors": errors}


def supervisor(state: State):
    text = "\n".join(state["contexts"])
    agents = ["bug", "quality"] if state["contexts"] else []
    if SENSITIVE.search(text):
        agents.append("security")
    if any(has_nested_loop(f["source_code"] or "") for f in state["files"]):
        agents.append("performance")
    return {"agents": agents}


def make_agent(name, ask):
    async def node(state: State):
        found, errors = [], []
        for context in state["contexts"]:
            try:
                found += [{**f.model_dump(), "source": "llm",
                           "validation_status": "pending"}
                          for f in await ask(name, context)]
            except Exception:
                errors.append(f"{name} agent failed on one file")
        return {"findings": found, "errors": errors}
    return node


def report(state: State):
    sources = {f["file_path"]: f["source_code"] for f in state["files"]}
    issues, seen = [], set()
    for item in state.get("findings", []):
        f = dict(item)
        lines = state["added"].get(f["file_path"], [])
        if not any(f["start_line"] <= n <= f["end_line"] for n in lines):
            continue
        key = (f["file_path"], f["start_line"], f["category"])
        if key in seen:
            continue
        seen.add(key)
        if f["source"] == "llm":
            quoted = f["original_code"].strip()
            ok = quoted and quoted in redact(sources[f["file_path"]])
            f["validation_status"] = "validated" if ok else "needs_review"
        issues.append(f)
    score = max(0, 100 - sum(PENALTY[i["severity"]] for i in issues
                             if i["validation_status"] == "validated"))
    partial = bool(state.get("errors")) or not state["contexts"]
    return {"report": {
        "quality_score": score if state["contexts"] else None,
        "summary": f"{len(issues)} issue(s) found"
                   + (" (partial review)" if partial else ""),
        "partial": partial, "agents": state["agents"],
        "errors": state.get("errors", []), "issues": issues}}


def build_graph(ask):
    graph = StateGraph(State)
    graph.add_node("prepare", prepare)
    graph.add_node("supervisor", supervisor)
    graph.add_node("make_report", report)
    names = ["bug", "security", "performance", "quality"]
    for name in names:
        graph.add_node(name, make_agent(name, ask))
        graph.add_edge(name, "make_report")
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "supervisor")
    graph.add_conditional_edges("supervisor", lambda s: s["agents"] or "make_report",
                                names + ["make_report"])
    graph.add_edge("make_report", END)
    return graph.compile()
