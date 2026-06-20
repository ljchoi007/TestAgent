# backend/app/main.py
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from temporalio.client import Client
from .settings import settings
from .workflows import AgentWorkflow
 
app = FastAPI(title="Agent API")
app.add_middleware(
    CORSMiddleware, allow_origins=["http://localhost:3000"],
    allow_methods=["*"], allow_headers=["*"],
)
 
class ChatIn(BaseModel):
    message: str
 
class ChatOut(BaseModel):
    workflow_id: str
 
class ApprovalIn(BaseModel):
    approved: bool
 
async def get_client() -> Client:
    return await Client.connect(
        settings.temporal_address,
        namespace=settings.temporal_namespace,
    )
 
@app.post("/chat", response_model=ChatOut)
async def chat(payload: ChatIn):
    client = await get_client()
    workflow_id = f"agent-{uuid.uuid4()}"
    await client.start_workflow(
        AgentWorkflow.run, payload.message,
        id=workflow_id,
        task_queue=settings.temporal_task_queue,
    )
    return ChatOut(workflow_id=workflow_id)
 
@app.get("/status/{workflow_id}")
async def status(workflow_id: str):
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    try:
        return await handle.query(AgentWorkflow.get_status)
    except Exception as e:
        raise HTTPException(404, str(e))
 
@app.post("/approve/{workflow_id}")
async def approve(workflow_id: str, decision: ApprovalIn):
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    await handle.signal(AgentWorkflow.submit_approval, decision.approved)
    return {"ok": True}
 
@app.get("/health")
async def health():
    return {"ok": True}