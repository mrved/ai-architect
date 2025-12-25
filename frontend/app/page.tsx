'use client';

import React, { useState, useCallback, useEffect } from 'react';
import ReactFlow, {
  Node,
  Edge,
  Background,
  Controls,
  Connection,
  addEdge,
  useNodesState,
  useEdgesState,
  NodeTypes,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Send, Check } from 'lucide-react';

import CustomNode from './components/CustomNode';
import { getLayoutedElements } from '@/utils/layout';

const nodeTypes: NodeTypes = {
  custom: CustomNode,
};

// Initial state
const initialNodes: Node[] = [];
const initialEdges: Edge[] = [];

type GraphOperation = {
  op: 'add_node' | 'connect_node';
  id?: string;
  type?: string;
  capacity?: number;
  cost?: number;
  source?: string;
  target?: string;
  latency?: number;
  bandwidth?: number;
};

type ArchitectResponse = {
  operations: GraphOperation[];
};

export default function Home() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [hasGhosts, setHasGhosts] = useState(false);
  const [interventions, setInterventions] = useState<any[]>([]);
  const [failureRate, setFailureRate] = useState(0);

  const totalCost = nodes.reduce((sum, node) => sum + (node.data.cost || 0), 0);

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const triggerSimulation = async (currentNodes: Node[] = nodes, currentEdges: Edge[] = edges, rate: number = failureRate) => {
     // Only simulate committed nodes or all? 
     // "Users can watch the graph turn red". Usually implies live state.
     // We will send all nodes, but backend treats them.
     
     const committedNodes = currentNodes.filter(n => n.data.status !== 'ghost');
     if (committedNodes.length === 0) return;

     const graphPayload = {
      nodes: committedNodes.map(n => ({
        id: n.id,
        type: n.data.type,
        capacity: n.data.capacity,
        cost: n.data.cost,
        status: n.data.status
      })),
      edges: currentEdges.map(e => ({
        source: e.source,
        target: e.target,
        latency: 0, 
        bandwidth: 0
      })),
      simulation_config: {
        traffic_pattern: 'constant',
        duration: 5,
        failure_rate: rate / 100.0 // Slider is 0-100
      }
    };

    try {
      await fetch('/api/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(graphPayload),
      });
    } catch (e) {
      console.error("Failed to start simulation", e);
    }
  };

  // Debounce simulation on slider change
  useEffect(() => {
      const timer = setTimeout(() => {
          triggerSimulation(nodes, edges, failureRate);
      }, 500);
      return () => clearTimeout(timer);
  }, [failureRate]);

  const handleGenerate = async () => {
    if (!prompt) return;
    setLoading(true);
    
    try {
      // Clear existing ghosts if needed, or just append? 
      // For now, let's clear to show the "Unfolding" clearly from scratch or append.
      // The instructions imply a new request might build a new graph or add to it.
      // Let's reset for simplicity of the demo flow.
      setNodes([]);
      setEdges([]);

      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });
      
      if (!res.ok) throw new Error('Failed to fetch');
      
      const data: ArchitectResponse = await res.json();
      
      const newNodes: Node[] = [];
      const newEdges: Edge[] = [];

      data.operations.forEach((op) => {
        if (op.op === 'add_node' && op.id && op.type) {
          newNodes.push({
            id: op.id,
            type: 'custom',
            position: { x: 0, y: 0 }, // Will be layouted
            data: { 
              label: op.id, 
              type: op.type, 
              capacity: op.capacity, 
              cost: op.cost, 
              status: 'ghost' 
            },
          });
        } else if (op.op === 'connect_node' && op.source && op.target) {
          newEdges.push({
            id: `e${op.source}-${op.target}`,
            source: op.source,
            target: op.target,
            animated: true,
            style: { strokeDasharray: '5,5' },
          });
        }
      });

      const layouted = getLayoutedElements(newNodes, newEdges);
      setNodes(layouted.nodes);
      setEdges(layouted.edges);
      setHasGhosts(true);

    } catch (error) {
      console.error(error);
      alert('Failed to generate architecture');
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async () => {
    const updatedNodes = nodes.map((node) => ({
        ...node,
        data: { ...node.data, status: 'committed' }
    }));
    
    const updatedEdges = edges.map((edge) => ({
        ...edge,
        style: { ...edge.style, strokeDasharray: undefined, stroke: 'black' },
        animated: false
    }));

    setNodes(updatedNodes);
    setEdges(updatedEdges);
    setHasGhosts(false);
    setInterventions([]); // Clear interventions on new commit

    // Trigger Simulation immediately with updated state
    triggerSimulation(updatedNodes, updatedEdges, failureRate);
  };

  useEffect(() => {
    // Connect to WebSocket
    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/ws';
    const ws = new WebSocket(wsUrl);
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        console.log("Simulation Results:", data);
        
        if (data.node_health) {
          setNodes((nds) => 
            nds.map((node) => {
              const health = data.node_health[node.id];
              if (health && health.status === 'critical') {
                return {
                  ...node,
                  data: { ...node.data, status: 'critical' }
                };
              }
              return node;
            })
          );
        }

        if (data.interventions && data.interventions.length > 0) {
            setInterventions(data.interventions);
        }

      } catch (e) {
        console.error("Error parsing WS message", e);
      }
    };

    return () => {
      ws.close();
    };
  }, [setNodes]);

  const applyIntervention = (intervention: any) => {
      const newNodes: Node[] = [...nodes];
      const newEdges: Edge[] = [...edges];

      intervention.operations.forEach((op: GraphOperation) => {
        if (op.op === 'add_node' && op.id) {
          newNodes.push({
            id: op.id,
            type: 'custom',
            position: { x: 0, y: 0 }, // Will be layouted
            data: { 
              label: op.id, 
              type: op.type || 'Unknown', 
              capacity: op.capacity, 
              cost: op.cost, 
              status: 'ghost' 
            },
          });
        } else if (op.op === 'connect_node' && op.source && op.target) {
          newEdges.push({
            id: `e${op.source}-${op.target}`,
            source: op.source,
            target: op.target,
            animated: true,
            style: { strokeDasharray: '5,5' },
          });
        }
      });

      const layouted = getLayoutedElements(newNodes, newEdges);
      setNodes(layouted.nodes);
      setEdges(layouted.edges);
      setHasGhosts(true);
      setInterventions([]); // Dismiss intervention
  };

  return (
    <div style={{ width: '100vw', height: '100vh' }} className="relative">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        fitView
      >
        <Controls />
        <Background />
      </ReactFlow>

      {/* Floating UI Panel */}
      <div className="absolute top-4 right-4 z-10 flex flex-col gap-2">
         <div className="bg-white p-2 rounded-lg shadow-md border border-gray-200 text-sm font-medium">
             Current Cost: <span className="font-bold text-green-600">${totalCost}/mo</span>
         </div>
      </div>

      <div className="absolute top-4 left-4 z-10 flex flex-col gap-2 w-96">
        <div className="bg-white p-4 rounded-lg shadow-lg border border-gray-200">
          <h2 className="text-lg font-bold mb-2">Jules Architect</h2>
          <div className="flex gap-2 mb-4">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g. 'Start a ride-sharing app'"
              className="flex-1 border p-2 rounded text-sm"
              onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
            />
            <button
              onClick={handleGenerate}
              disabled={loading}
              aria-label="Generate Architecture"
              className="bg-blue-600 text-white p-2 rounded hover:bg-blue-700 disabled:bg-blue-300"
            >
              {loading ? '...' : <Send size={16} />}
            </button>
          </div>
          
          <div className="flex flex-col gap-1">
              <label className="text-xs font-semibold text-gray-500">Chaos Level (Failure Rate: {failureRate}%)</label>
              <input 
                type="range" 
                min="0" 
                max="100" 
                value={failureRate} 
                onChange={(e) => setFailureRate(parseInt(e.target.value))}
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-red-500"
              />
          </div>
        </div>

        {hasGhosts && (
          <div className="bg-white p-4 rounded-lg shadow-lg border border-gray-200 animate-in fade-in slide-in-from-top-4">
            <div className="flex justify-between items-center">
              <span className="text-sm font-medium text-gray-600">Proposed Architecture</span>
              <button
                onClick={handleApprove}
                className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 text-sm font-bold shadow-sm"
              >
                <Check size={16} /> Approve Plan
              </button>
            </div>
          </div>
        )}

        {interventions.map((intervention, idx) => (
            <div key={idx} className="bg-yellow-50 p-4 rounded-lg shadow-lg border border-yellow-200 animate-in fade-in slide-in-from-top-4">
                <div className="flex flex-col gap-2">
                    <span className="text-sm font-medium text-yellow-800">
                        <span className="font-bold">Jules:</span> {intervention.message}
                    </span>
                    <div className="flex gap-2 justify-end">
                         <button 
                            onClick={() => setInterventions(prev => prev.filter((_, i) => i !== idx))}
                            className="text-xs text-gray-500 hover:text-gray-700 px-2 py-1"
                         >
                             Ignore
                         </button>
                         <button
                            onClick={() => applyIntervention(intervention)}
                            className="bg-yellow-100 text-yellow-800 px-3 py-1 rounded hover:bg-yellow-200 text-xs font-bold border border-yellow-300"
                        >
                            Fix it
                        </button>
                    </div>
                </div>
            </div>
        ))}
      </div>
    </div>
  );
}
