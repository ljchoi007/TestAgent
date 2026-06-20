# backend/app/workflows.py
from datetime import timedelta
from typing import Optional
from temporalio import workflow, activity
 
with workflow.unsafe.imports_passed_through():
    from langchain_core.messages import HumanMessage
    from .agent import agent, langfuse_handler
 
@activity.defn
async def run_agent_turn(message: str) -> dict:
    """One pass through the LangGraph agent."""
    result = agent.invoke(
        {"messages": [HumanMessage(content=message)],
         "context": "", "route": "", "pending_action": None},
        config={"callbacks": [langfuse_handler]},
    )
    return {
        "reply": result["messages"][-1].content,
        "pending_action": result.get("pending_action"),
    }
 
@activity.defn
async def execute_approved_action(action: dict) -> str:
    """Replace this with the real side effect (send email, etc)."""
    return f"Executed: {action['description']}"
 
@workflow.defn
class AgentWorkflow:
    def __init__(self) -> None:
        self._approval: Optional[bool] = None
        self._approval_received: bool = False
        self._pending: Optional[dict] = None
        self._status: str = "running"
        self._final_reply: str = ""
 
    @workflow.run
    async def run(self, message: str) -> str:
        result = await workflow.execute_activity(
            run_agent_turn, message,
            start_to_close_timeout=timedelta(minutes=5),
        )
        self._final_reply = result["reply"]
 
        pending = result.get("pending_action")
        if not pending:
            self._status = "complete"
            return self._final_reply
 
        # Pause and wait for a human signal. Workflow durably sleeps;
        # the process can crash and the wait survives.
        self._pending = pending
        self._status = "awaiting_approval"
        await workflow.wait_condition(
            lambda: self._approval_received,
            timeout=timedelta(hours=24),
        )
 
        if self._approval:
            outcome = await workflow.execute_activity(
                execute_approved_action, pending,
                start_to_close_timeout=timedelta(minutes=5),
            )
            self._final_reply = f"{result['reply']}\n\n[Action result: {outcome}]"
        else:
            self._final_reply = "Action rejected by reviewer."
 
        self._status = "complete"
        return self._final_reply
 
    @workflow.signal
    def submit_approval(self, approved: bool) -> None:
        self._approval = approved
        self._approval_received = True
 
    @workflow.query
    def get_status(self) -> dict:
        return {
            "status": self._status,
            "pending": self._pending,
            "reply": self._final_reply,
        }