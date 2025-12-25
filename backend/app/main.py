from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from app.models import ArchitectureGraph, ArchitectResponse
from app.llm import architect
from app.tasks import run_simulation
import asyncio
import redis.asyncio as redis
import json
import os

app = FastAPI(title="Jules Backend")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class PromptRequest(BaseModel):
    prompt: str

@app.get("/")
def read_root():
    return {"message": "Jules Backend is running"}

@app.get("/schema")
def get_schema():
    return ArchitectureGraph.model_json_schema()

@app.post("/generate", response_model=ArchitectResponse)
def generate_architecture(request: PromptRequest):
    """
    Accepts a prompt (e.g., "Start a ride-sharing app") and returns
    a list of graph operations (add_node, connect_node).
    """
    return architect.generate_architecture(request.prompt)

@app.post("/simulate")
def trigger_simulation(graph: ArchitectureGraph):
    """
    Triggers the Celery task to run the simulation.
    """
    # Convert Pydantic model to dict for Celery
    run_simulation.delay(graph.model_dump())
    return {"status": "Simulation started"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    r = redis.from_url(REDIS_URL)
    pubsub = r.pubsub()
    await pubsub.subscribe("simulation_results")
    
    try:
        while True:
            # We listen for messages from Redis and forward them to the WebSocket
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            if message:
                data = message["data"]
                # data is bytes, decode and send
                await websocket.send_text(data.decode("utf-8"))
            
            # Keep connection alive / allow other tasks
            await asyncio.sleep(0.01) 
    except WebSocketDisconnect:
        print("WebSocket disconnected")
    finally:
        await pubsub.unsubscribe("simulation_results")
        await r.close()
