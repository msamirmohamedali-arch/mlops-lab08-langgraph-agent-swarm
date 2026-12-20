from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .nodes import developer_node, qa_node, route_from_supervisor, supervisor_node
from .state import SwarmState


def build_graph(checkpointer):
    """Build the persistent specialist swarm and pause before QA for approval."""
    workflow = StateGraph(SwarmState)
    workflow.add_node("Supervisor", supervisor_node)
    workflow.add_node("Developer", developer_node)
    workflow.add_node("QA_Engineer", qa_node)

    workflow.add_edge(START, "Supervisor")
    workflow.add_conditional_edges(
        "Supervisor",
        route_from_supervisor,
        {
            "Developer": "Developer",
            "QA_Engineer": "QA_Engineer",
            "FINISH": END,
        },
    )
    workflow.add_edge("Developer", "Supervisor")
    workflow.add_edge("QA_Engineer", "Supervisor")

    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["QA_Engineer"],
    )
