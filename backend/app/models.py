from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field

class NodeState(str, Enum):
    DRAFT = "ghost"
    COMMITTED = "committed"
    CRITICAL = "critical"

class TrafficPattern(str, Enum):
    SPIKE = "spike"
    SINE_WAVE = "sine_wave"
    CONSTANT = "constant"

class Node(BaseModel):
    id: str
    type: str  # e.g., "Queue", "DB", "Service", "LoadBalancer", "Redis", "Postgres"
    capacity: Optional[float] = None
    cost: Optional[float] = None
    status: NodeState = NodeState.DRAFT
    # UI positioning might be needed later, but for the data contract between Brain and UI regarding architecture:
    # generic metadata field could be useful
    metadata: dict = Field(default_factory=dict)

class Edge(BaseModel):
    source: str
    target: str
    latency: Optional[float] = None # ms
    bandwidth: Optional[float] = None # Mbps/Gbps

class SimulationConfig(BaseModel):
    traffic_pattern: TrafficPattern = TrafficPattern.CONSTANT
    duration: int = 60 # seconds
    failure_rate: float = 0.0 # 0.0 to 1.0

class ArchitectureGraph(BaseModel):
    nodes: List[Node]
    edges: List[Edge]
    simulation_config: SimulationConfig

class GraphOperationType(str, Enum):
    ADD_NODE = "add_node"
    CONNECT_NODE = "connect_node"

class GraphOperation(BaseModel):
    op: GraphOperationType
    # For add_node
    id: Optional[str] = None
    type: Optional[str] = None
    capacity: Optional[float] = None
    cost: Optional[float] = None
    
    # For connect_node
    source: Optional[str] = None
    target: Optional[str] = None
    latency: Optional[float] = None
    bandwidth: Optional[float] = None

class ArchitectResponse(BaseModel):
    operations: List[GraphOperation]
