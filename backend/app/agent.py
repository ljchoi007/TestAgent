# backend/app/agent.py
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_anthropic import ChatAnthropic
#from langfuse.callback import CallbackHandler
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler
from .settings import settings
from .rag import retrieve_context
 
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    context: str
    route: str
    pending_action: dict | None  # surfaces actions that need approval
 
llm = ChatAnthropic(
    model="claude-haiku-4-5",
    api_key=settings.anthropic_api_key,
    temperature=0,
)
 
SENSITIVE_VERBS = ("send", "delete", "transfer", "deploy", "email")
 
def router(state: AgentState) -> AgentState:
    last = state["messages"][-1].content
    decision = (
        f"User question: {last}\n\n"
        "Reply with one word: RETRIEVE if this needs document lookup, "
        "or DIRECT if you can answer from general knowledge."
    )
    out = llm.invoke(decision).content.strip().upper()
    return {"route": "retrieve" if "RETRIEVE" in out else "direct"}
 
def retrieve_node(state: AgentState) -> AgentState:
    ctx = retrieve_context(state["messages"][-1].content)
    return {"context": ctx}
 
def answer_node(state: AgentState) -> AgentState:
    last = state["messages"][-1].content
    ctx = state.get("context", "")
    prompt = f"Context:\n{ctx}\n\nQuestion: {last}\n\nAnswer:" if ctx else last
    reply = llm.invoke(prompt)
    # Flag any action the agent proposes for approval.
    pending = None
    if any(v in last.lower() for v in SENSITIVE_VERBS):
        pending = {"description": last, "proposed_response": reply.content}
    return {"messages": [reply], "pending_action": pending}
 
def decide_next(state: AgentState) -> Literal["retrieve", "answer"]:
    return "retrieve" if state["route"] == "retrieve" else "answer"
 
graph = StateGraph(AgentState)
graph.add_node("router", router)
graph.add_node("retrieve", retrieve_node)
graph.add_node("answer", answer_node)
graph.set_entry_point("router")
graph.add_conditional_edges("router", decide_next,
                            {"retrieve": "retrieve", "answer": "answer"})
graph.add_edge("retrieve", "answer")
graph.add_edge("answer", END)
 
agent = graph.compile()
Langfuse(
    public_key=settings.langfuse_public_key,
    secret_key=settings.langfuse_secret_key,
    host=settings.langfuse_host,
)
langfuse_handler = CallbackHandler(
    #public_key=settings.langfuse_public_key,
    #secret_key=settings.langfuse_secret_key,
    #host=settings.langfuse_host,
)
print("Auth check:", get_client().auth_check())
'''
langfuse = Langfuse(
    public_key=settings.langfuse_public_key,
    secret_key=settings.langfuse_secret_key,
    host=settings.langfuse_host,
)
langfuse = get_client()
print(langfuse.auth_check())
langfuse_handler = CallbackHandler()
'''
