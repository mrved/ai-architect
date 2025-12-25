from typing import List
from app.models import GraphOperation, GraphOperationType, ArchitectResponse
import random

class MockArchitect:
    """
    Mocks the LLM architect behavior.
    In a real implementation, this would use LangChain to call an LLM.
    """
    
    def generate_architecture(self, prompt: str) -> ArchitectResponse:
        prompt = prompt.lower()
        operations = []
        
        if "ride-sharing" in prompt or "uber" in prompt or "lyft" in prompt:
            operations = [
                GraphOperation(op=GraphOperationType.ADD_NODE, id="lb", type="LoadBalancer", capacity=10000, cost=200),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="api", type="API Gateway", capacity=5000, cost=150),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="svc", type="Service", capacity=1000, cost=100),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="redis", type="Redis", capacity=20000, cost=300),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="pg", type="Postgres", capacity=500, cost=400),
                
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="lb", target="api", latency=5),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="api", target="svc", latency=10),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="svc", target="redis", latency=2),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="svc", target="pg", latency=20),
            ]
        elif "e-commerce" in prompt or "shop" in prompt:
             operations = [
                GraphOperation(op=GraphOperationType.ADD_NODE, id="cdn", type="CDN", capacity=50000, cost=500),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="fe", type="Frontend", capacity=2000, cost=100),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="auth", type="Auth Service", capacity=1000, cost=100),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="catalog", type="Catalog Service", capacity=1000, cost=100),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="db", type="Database", capacity=1000, cost=300),

                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="cdn", target="fe", latency=20),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="fe", target="auth", latency=50),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="fe", target="catalog", latency=50),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="catalog", target="db", latency=10),
             ]
        else:
             # Default simple architecture
            operations = [
                GraphOperation(op=GraphOperationType.ADD_NODE, id="user", type="User", capacity=1, cost=0),
                GraphOperation(op=GraphOperationType.ADD_NODE, id="server", type="Server", capacity=100, cost=50),
                GraphOperation(op=GraphOperationType.CONNECT_NODE, source="user", target="server", latency=50),
            ]
            
        return ArchitectResponse(operations=operations)

architect = MockArchitect()
