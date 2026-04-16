import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { Database, GitBranch, Cpu, Filter, MessageSquare, Brain, HardDrive, User } from 'lucide-react';

const nodeIcons = {
    input: User,
    retrieval: Database,
    scorer: Cpu,
    filter: Filter,
    response: MessageSquare,
    extraction: Brain,
    storage: HardDrive,
};

const statusColors = {
    pending: 'border-zinc-800 bg-zinc-950',
    running: 'border-yellow-400/40 bg-zinc-950 node-running',
    complete: 'border-zinc-800 bg-zinc-950 node-complete',
};

const statusDotColors = {
    pending: 'bg-zinc-700',
    running: 'bg-yellow-400 animate-pulse',
    complete: 'bg-green-400',
};

const CustomNode = memo(({ data }) => {
    const { label, type, status, nodeData, duration_ms, isSelected } = data;
    const Icon = nodeIcons[type] || GitBranch;
    const borderClass = statusColors[status] || statusColors.pending;
    const dotClass = statusDotColors[status] || statusDotColors.pending;

    return (
        <div
            data-testid={`flow-node-${data.nodeId}`}
            className={`relative border rounded-sm p-3 min-w-[200px] max-w-[220px] transition-all duration-200 ${borderClass} ${isSelected ? 'ring-1 ring-yellow-400 ring-offset-0' : ''}`}
        >
            {type !== 'input' && (
                <Handle type="target" position={Position.Top} className="!bg-zinc-600 !border-zinc-500 !w-2 !h-2" />
            )}

            <div className="flex items-center gap-2 mb-1.5">
                <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${dotClass}`} />
                <Icon size={13} className="text-zinc-400 shrink-0" />
                <span className="text-xs font-medium text-zinc-200 truncate font-heading">{label}</span>
            </div>

            {status === 'complete' && nodeData && (
                <div className="text-[10px] font-mono text-zinc-500 space-y-0.5">
                    {type === 'input' && <p className="truncate">"{nodeData.message}"</p>}
                    {type === 'retrieval' && <p>{nodeData.candidates_found} candidates</p>}
                    {type === 'scorer' && <p>{nodeData.memories_scored} scored</p>}
                    {type === 'filter' && (
                        <p>
                            <span className="text-emerald-400">{nodeData.passed} passed</span>
                            {' / '}
                            <span className="text-zinc-500">{nodeData.filtered_out} filtered</span>
                        </p>
                    )}
                    {type === 'response' && <p className="truncate">{nodeData.response_preview}</p>}
                    {type === 'extraction' && <p>{nodeData.extracted_count} extracted</p>}
                    {type === 'storage' && <p>{nodeData.stored_count} stored</p>}
                </div>
            )}

            {status === 'complete' && duration_ms !== undefined && (
                <div className="text-[9px] font-mono text-zinc-600 mt-1">{Math.round(duration_ms)}ms</div>
            )}

            {type !== 'storage' && (
                <Handle type="source" position={Position.Bottom} className="!bg-zinc-600 !border-zinc-500 !w-2 !h-2" />
            )}
        </div>
    );
});

CustomNode.displayName = 'CustomNode';

export default CustomNode;
