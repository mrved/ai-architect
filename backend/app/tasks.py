from app.celery_app import celery_app
from app.models import ArchitectureGraph
import time
import random

@celery_app.task(name="run_simulation")
def run_simulation(graph_data: dict):
    """
    Simulates the given architecture graph.
    Input: JSON dictionary of ArchitectureGraph.
    Output: Simulation results (metrics).
    """
    print(f"Starting simulation for graph with {len(graph_data.get('nodes', []))} nodes...")
    
    from app.simulation import simulate_topology
    results = simulate_topology(graph_data)
    
    # Run Watcher
    from app.watcher import analyze_results
    interventions = analyze_results(results, graph_data.get("nodes", []))
    
    # Add interventions to results (convert Pydantic to dict)
    results["interventions"] = [i.model_dump() for i in interventions]
        
    print("Simulation complete. Publishing results...")
    
    # Publish to Redis PubSub
    import redis
    import json
    import os
    
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    r = redis.from_url(REDIS_URL)
    r.publish("simulation_results", json.dumps(results))
    
    return results
