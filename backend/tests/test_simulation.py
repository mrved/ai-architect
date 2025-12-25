from app.simulation import simulate_topology
from app.models import ArchitectureGraph, GraphOperation, GraphOperationType
from app.watcher import analyze_results

def test_simulation_run():
    # Setup a simple graph
    graph_data = {
        "nodes": [
            {"id": "user", "type": "User", "capacity": 1},
            {"id": "server", "type": "Server", "capacity": 10},
        ],
        "edges": [
            {"source": "user", "target": "server", "latency": 10}
        ],
        "simulation_config": {
            "traffic_pattern": "constant",
            "duration": 1
        }
    }
    
    results = simulate_topology(graph_data)
    assert "metrics" in results
    assert "node_health" in results
    assert results["metrics"]["total_requests"] >= 0

def test_watcher_suggestion():
    # Mock results with high latency
    results = {
        "metrics": {
            "average_latency_ms": 300 # > 200
        },
        "node_health": {}
    }
    
    nodes = [{"id": "db", "type": "Postgres"}]
    interventions = analyze_results(results, nodes)
    
    assert len(interventions) > 0
    assert "Redis" in interventions[0].message
