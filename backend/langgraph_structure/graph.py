from langgraph.graph import END, StateGraph

from .nodes.generate_answer import generate_node
from .nodes.rewrite_question import rewrite_question_node
from .nodes.retrieve import retrieve_node
from .nodes.router import route_after_router, router_node
from .state import GraphState
from .tools.web_search import web_search_node


def create_graph():
    workflow = StateGraph(GraphState)

    workflow.add_node("router", router_node)
    workflow.add_node("rewrite", rewrite_question_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("web_search_node", web_search_node)
    workflow.add_node("generate", generate_node)

    workflow.set_entry_point("router")

    workflow.add_conditional_edges(
        "router",
        route_after_router,
        {
            "ask_clarify": "rewrite",
            "no_search": "web_search_node",
            "retrieve": "retrieve",
            "generate": "generate",
        },
    )

    workflow.add_edge("rewrite", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("web_search_node", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()


graph = create_graph()
