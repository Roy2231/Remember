import { useState, useEffect, useCallback, useMemo } from 'react';
import { ReactFlow, Background, Controls, useNodesState, useEdgesState } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import CustomNode from './CustomNode';
import { Activity, X } from 'lucide-react';
import { ScrollArea } from '@/components/ui/scroll-area';

const nodeTypes = { custom: CustomNode };

const NODE_DEFS = [
    { id: 'user_input', type: 'input', x: 0, y: 0 },
    { id: 'pinecone_retrieval', type: 'retrieval', x: 0, y: 110 },
    { id: 'relevance_scorer', type: 'scorer', x: 0, y: 220 },
    { id: 'threshold_filter', type: 'filter', x: 0, y: 330 },
    { id: 'final_response', type: 'response', x: 0, y: 440 },
    { id: 'memory_extraction', type: 'extraction', x: 0, y: 550 },
    { id: 'memory_storage', type: 'storage', x: 0, y: 660 },
];

const EDGE_DEFS = [
    { source: 'user_input', target: 'pinecone_retrieval' },
    { source: 'pinecone_retrieval', target: 'relevance_scorer' },
    { source: 'relevance_scorer', target: 'threshold_filter' },
    { source: 'threshold_filter', target: 'final_response' },
    { source: 'final_response', target: 'memory_extraction' },
    { source: 'memory_extraction', target: 'memory_storage' },
];

export default function ExecutionVisualizer({ execution }) {
    const [animStep, setAnimStep] = useState(-1);
    const [selectedNode, setSelectedNode] = useState(null);
    const [nodes, setNodes, onNodesChange] = useNodesState([]);
    const [edges, setEdges, onEdgesChange] = useEdgesState([]);

    const executionId = execution?.id;

    // Reset animation when execution changes
    useEffect(() => {
        if (!execution) {
            setAnimStep(-1);
            setSelectedNode(null);
            return;
        }
        setAnimStep(0);
        setSelectedNode(null);
        const timer = setInterval(() => {
            setAnimStep(prev => {
                if (prev >= execution.nodes.length - 1) {
                    clearInterval(timer);
                    return execution.nodes.length;
                }
                return prev + 1;
            });
        }, 400);
        return () => clearInterval(timer);
    }, [executionId]);

    // Build flow nodes and edges based on animation step
    useEffect(() => {
        if (!execution) {
            setNodes([]);
            setEdges([]);
            return;
        }

        const flowNodes = NODE_DEFS.map((def, idx) => {
            const execNode = execution.nodes.find(n => n.id === def.id);
            let status = 'pending';
            if (idx < animStep) status = 'complete';
            else if (idx === animStep) status = 'running';

            return {
                id: def.id,
                type: 'custom',
                position: { x: def.x, y: def.y },
                data: {
                    nodeId: def.id,
                    label: execNode?.label || def.id,
                    type: def.type,
                    status,
                    nodeData: status !== 'pending' ? execNode?.data : null,
                    duration_ms: status === 'complete' ? execNode?.duration_ms : undefined,
                    isSelected: selectedNode === def.id,
                },
            };
        });

        const flowEdges = EDGE_DEFS.map((e, idx) => ({
            id: `e-${e.source}-${e.target}`,
            source: e.source,
            target: e.target,
            animated: idx < animStep,
            style: {
                stroke: idx < animStep ? 'hsl(220 70% 50% / 0.5)' : 'hsl(240 4% 20%)',
                strokeWidth: 1.5,
            },
        }));

        setNodes(flowNodes);
        setEdges(flowEdges);
    }, [execution, animStep, selectedNode, setNodes, setEdges]);

    const onNodeClick = useCallback((_, node) => {
        setSelectedNode(prev => prev === node.id ? null : node.id);
    }, []);

    const selectedNodeData = useMemo(() => {
        if (!selectedNode || !execution) return null;
        return execution.nodes.find(n => n.id === selectedNode);
    }, [selectedNode, execution]);

    if (!execution) {
        return (
            <div className="flex-1 h-full flex items-center justify-center bg-zinc-950" data-testid="execution-placeholder">
                <div className="text-center space-y-3">
                    <Activity size={32} className="text-zinc-700 mx-auto" />
                    <p className="text-sm text-zinc-600 font-heading">Send a message to trace the memory pipeline</p>
                    <p className="text-xs text-zinc-700">See how memories are retrieved, scored, and injected</p>
                </div>
            </div>
        );
    }

    return (
        <div className="flex-1 h-full flex relative" data-testid="execution-visualizer">
            <div className="flex-1 h-full">
                <div className="px-3 py-2 border-b border-zinc-800 flex items-center justify-between bg-zinc-950/80">
                    <div className="flex items-center gap-2">
                        <Activity size={13} className="text-blue-400" />
                        <span className="text-xs font-medium text-zinc-300 font-heading">Execution Pipeline</span>
                    </div>
                    <span className="text-[10px] font-mono text-zinc-600">
                        {execution.total_duration_ms ? `${Math.round(execution.total_duration_ms)}ms total` : ''}
                    </span>
                </div>
                <div style={{ height: 'calc(100% - 37px)' }}>
                    <ReactFlow
                        nodes={nodes}
                        edges={edges}
                        onNodesChange={onNodesChange}
                        onEdgesChange={onEdgesChange}
                        onNodeClick={onNodeClick}
                        nodeTypes={nodeTypes}
                        fitView
                        fitViewOptions={{ padding: 0.3 }}
                        colorMode="dark"
                        proOptions={{ hideAttribution: true }}
                        minZoom={0.5}
                        maxZoom={1.5}
                        nodesDraggable={false}
                    >
                        <Background color="hsl(240 4% 12%)" gap={20} size={1} />
                        <Controls showInteractive={false} />
                    </ReactFlow>
                </div>
            </div>

            {selectedNodeData && (
                <div className="w-[280px] border-l border-zinc-800 bg-zinc-900/80 flex flex-col node-data-panel" data-testid="node-detail-panel">
                    <div className="px-3 py-2 border-b border-zinc-800 flex items-center justify-between">
                        <span className="text-xs font-medium text-zinc-300 font-heading">{selectedNodeData.label}</span>
                        <button
                            onClick={() => setSelectedNode(null)}
                            className="text-zinc-500 hover:text-zinc-300 transition-colors"
                            data-testid="close-node-detail"
                        >
                            <X size={14} />
                        </button>
                    </div>
                    <ScrollArea className="flex-1">
                        <div className="p-3">
                            <div className="text-[10px] font-mono text-zinc-500 mb-2">
                                {selectedNodeData.duration_ms !== undefined && `Duration: ${Math.round(selectedNodeData.duration_ms)}ms`}
                            </div>
                            <pre className="text-[10px] font-mono text-zinc-400 whitespace-pre-wrap break-words leading-relaxed">
                                {JSON.stringify(selectedNodeData.data, null, 2)}
                            </pre>
                        </div>
                    </ScrollArea>
                </div>
            )}
        </div>
    );
}
