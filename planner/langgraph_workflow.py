from typing import TypedDict

from langgraph.graph import StateGraph, END

from planner.llm_planner import generate_plan
from automation.test_runner import run_test_plan
from reporting.failure_analyzer import analyze_failure
from reporting.bug_report_generator import generate_bug_report


class VisionQAState(TypedDict):
    task: str
    plan: dict
    validation_result: dict
    analysis: dict
    report: str


# -------------------------
# Planner Node
# -------------------------

def planner_node(state: VisionQAState):

    plan = generate_plan(
        state["task"]
    )

    return {
        **state,
        "plan": plan
    }


# -------------------------
# Execution Node
# -------------------------

def execution_node(state: VisionQAState):

    validation_result = run_test_plan(
        state["plan"]
    )

    return {
        **state,
        "validation_result": validation_result
    }


# -------------------------
# Analyzer Node
# -------------------------

def analyzer_node(state: VisionQAState):

    analysis = analyze_failure(
        state["validation_result"]
    )

    return {
        **state,
        "analysis": analysis
    }


# -------------------------
# Report Node
# -------------------------

def report_node(state: VisionQAState):

    report = generate_bug_report(
        state["task"],
        state["analysis"]
    )

    return {
        **state,
        "report": report
    }


# -------------------------
# Build Graph
# -------------------------

graph = StateGraph(VisionQAState)

graph.add_node(
    "planner",
    planner_node
)

graph.add_node(
    "executor",
    execution_node
)

graph.add_node(
    "analyzer",
    analyzer_node
)

graph.add_node(
    "reporter",
    report_node
)

graph.set_entry_point(
    "planner"
)

graph.add_edge(
    "planner",
    "executor"
)

graph.add_edge(
    "executor",
    "analyzer"
)

graph.add_edge(
    "analyzer",
    "reporter"
)

graph.add_edge(
    "reporter",
    END
)

visionqa_workflow = graph.compile()