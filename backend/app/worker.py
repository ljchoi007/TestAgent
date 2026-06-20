# backend/app/worker.py
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
from .settings import settings
from .workflows import AgentWorkflow, run_agent_turn, execute_approved_action
 
async def main():
    client = await Client.connect(
        settings.temporal_address,
        namespace=settings.temporal_namespace,
    )
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[AgentWorkflow],
        activities=[run_agent_turn, execute_approved_action],
    )
    print(f"Worker started on task queue: {settings.temporal_task_queue}")
    await worker.run()
 
if __name__ == "__main__":
    asyncio.run(main())