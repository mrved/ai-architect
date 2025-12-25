import simpy
import random
from app.models import ArchitectureGraph, Node, TrafficPattern

class SimulationMetrics:
    def __init__(self):
        self.request_latencies = []
        self.dropped_requests = 0
        self.total_requests = 0
        self.node_loads = {} # node_id -> [load_samples]

class SystemSimulation:
    def __init__(self, graph: ArchitectureGraph):
        self.env = simpy.Environment()
        self.graph = graph
        self.nodes = {n.id: n for n in graph.nodes}
        self.edges_map = {} # source_id -> [target_ids]
        for edge in graph.edges:
            if edge.source not in self.edges_map:
                self.edges_map[edge.source] = []
            self.edges_map[edge.source].append(edge)
            
        self.resources = {} # node_id -> simpy.Resource
        self.metrics = SimulationMetrics()
        
        self._setup_resources()
        
    def _setup_resources(self):
        for node in self.graph.nodes:
            # Map type/capacity to SimPy Resource
            # Default capacity 1 if not specified, or derived from node type
            capacity = int(node.capacity) if node.capacity else 1
            
            # For simplicity, we model everything as a Resource with limited slots.
            # Processing time will be modeled in the visit process.
            self.resources[node.id] = simpy.Resource(self.env, capacity=max(1, capacity))
            self.metrics.node_loads[node.id] = []

    def _get_processing_time(self, node: Node):
        # Heuristic processing times based on type
        ntype = node.type.lower()
        if "db" in ntype or "postgres" in ntype:
            return 0.05 # 50ms
        if "redis" in ntype or "cache" in ntype:
            return 0.001 # 1ms
        if "service" in ntype or "api" in ntype:
            return 0.02 # 20ms
        return 0.01

    def _get_edge_latency(self, source: str, target: str):
        # Find edge
        if source in self.edges_map:
            for edge in self.edges_map[source]:
                if edge.target == target:
                    return (edge.latency or 0) / 1000.0 # convert ms to seconds
        return 0

    def process_request(self, request_id, current_node_id):
        node = self.nodes[current_node_id]
        resource = self.resources[current_node_id]
        
        # Chaos: Random Failure
        if random.random() < self.graph.simulation_config.failure_rate:
            self.metrics.dropped_requests += 1
            return # Request failed

        start_wait = self.env.now
        
        # Monitor Queue Depth / Load (simplified as "users in system")
        # In a real sim, we'd sample this periodically or use a Monitor
        
        with resource.request() as req:
            # Wait for resource
            yield req
            wait_time = self.env.now - start_wait
            
            # Processing
            proc_time = self._get_processing_time(node)
            yield self.env.timeout(proc_time)
            
            # Route to next nodes
            if current_node_id in self.edges_map:
                # For now, duplicate request to all targets (fan-out) or random?
                # Let's assume sequential flow or load balancing.
                # If multiple targets, let's pick one for LB, all for Services? 
                # Simple logic: If multiple targets, pick ONE (Load Balancing) if type is LB, else fan-out?
                # Let's just fan-out to all connected nodes for this "Ghost" phase simplicity, 
                # or random walk.
                # "User" -> "LB" -> "API" -> "Svc"
                
                targets = self.edges_map[current_node_id]
                if targets:
                    # Pick one random target to simulate flow, unless it's a specific pattern
                    # But for "Architecture", usually flow is directed.
                    # We'll just pick one random next hop to simulate a request path.
                    selected_edge = random.choice(targets)
                    
                    # Network latency
                    yield self.env.timeout((selected_edge.latency or 0) / 1000.0)
                    
                    yield self.env.process(self.process_request(request_id, selected_edge.target))

            else:
                # End of chain
                total_time = self.env.now - request_id['start_time']
                self.metrics.request_latencies.append(total_time)

    def traffic_generator(self):
        # Determine arrival rate based on simulation_config
        # Constant: 10 RPS -> 0.1s interval
        interval = 0.1 
        if self.graph.simulation_config.traffic_pattern == TrafficPattern.SPIKE:
            interval = 0.02 # 50 RPS
            
        i = 0
        while True:
            yield self.env.timeout(random.expovariate(1.0 / interval))
            i += 1
            
            # Find entry points (nodes with no incoming edges? Or explicit "User" / "LoadBalancer" type?)
            # Heuristic: Find nodes named "User" or "LoadBalancer" or nodes with in-degree 0
            # For this MVP, let's assume first node in list or nodes with type "User"/"LoadBalancer"
            
            entry_nodes = [n for n in self.graph.nodes if n.type.lower() in ["user", "loadbalancer", "client", "gateway"]]
            if not entry_nodes:
                entry_nodes = [self.graph.nodes[0]] if self.graph.nodes else []
                
            for node in entry_nodes:
                self.metrics.total_requests += 1
                req = {'id': i, 'start_time': self.env.now}
                self.env.process(self.process_request(req, node.id))

    def run(self):
        self.env.process(self.traffic_generator())
        self.env.run(until=self.graph.simulation_config.duration)
        
        return self._collect_results()

    def _collect_results(self):
        avg_latency = 0
        if self.metrics.request_latencies:
            avg_latency = sum(self.metrics.request_latencies) / len(self.metrics.request_latencies)
            
        node_health = {}
        for nid, res in self.resources.items():
            # Simple health check: Utilization or Queue?
            # If queue is large, it's unhealthy.
            is_critical = len(res.queue) > 5 # Arbitrary threshold
            node_health[nid] = {
                "status": "critical" if is_critical else "healthy",
                "queue_depth": len(res.queue),
                "utilization": res.count / res.capacity
            }
            
        return {
            "metrics": {
                "average_latency_ms": avg_latency * 1000,
                "total_requests": self.metrics.total_requests,
                "dropped_requests": self.metrics.dropped_requests # We didn't implement dropping yet, but could if queue full
            },
            "node_health": node_health
        }

def simulate_topology(graph_data: dict):
    graph = ArchitectureGraph(**graph_data)
    sim = SystemSimulation(graph)
    return sim.run()
