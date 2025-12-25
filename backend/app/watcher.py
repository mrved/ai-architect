from typing import List, Optional
from pydantic import BaseModel
from app.models import GraphOperation, GraphOperationType

class Intervention(BaseModel):
    message: str
    operations: List[GraphOperation]

def analyze_results(results: dict, graph_nodes: list) -> List[Intervention]:
    """
    Analyzes simulation results and suggests interventions.
    """
    interventions = []
    metrics = results.get("metrics", {})
    node_health = results.get("node_health", {})
    
    # Check for high latency
    avg_latency = metrics.get("average_latency_ms", 0)
    if avg_latency > 200:
        # Suggest caching if DB is present and under load
        db_nodes = [n for n in graph_nodes if n['type'] in ["DB", "Postgres", "Database"]]
        if db_nodes:
            target_db = db_nodes[0]
            interventions.append(Intervention(
                message=f"High latency detected ({avg_latency:.2f}ms). Consider adding a Redis Cache before {target_db['id']}.",
                operations=[
                    GraphOperation(
                        op=GraphOperationType.ADD_NODE, 
                        id=f"cache-{target_db['id']}", 
                        type="Redis", 
                        capacity=5000, 
                        cost=200
                    ),
                    GraphOperation(
                        op=GraphOperationType.CONNECT_NODE,
                        source=f"cache-{target_db['id']}",
                        target=target_db['id'],
                        latency=1
                    )
                    # Note: Ideally we'd rewire the connection from Service -> DB to Service -> Cache -> DB
                    # But for this MVP, just adding the node is the visual cue.
                ]
            ))
            
    # Check for dropped requests or unhealthy nodes
    for node_id, health in node_health.items():
        if health["status"] == "critical":
            interventions.append(Intervention(
                message=f"Node {node_id} is critical. Auto-scaling recommended.",
                operations=[
                    GraphOperation(
                        op=GraphOperationType.ADD_NODE,
                        id=f"{node_id}-replica",
                        type=f"Replica of {node_id}",
                        capacity=1000,
                        cost=100
                    )
                ]
            ))

    return interventions
