import { useState } from 'react';
import { Search, Trash2, Database, ThumbsUp, ThumbsDown } from 'lucide-react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';

function ScoreBar({ value, color, label }) {
    return (
        <div className="flex items-center gap-2">
            <span className="text-[9px] font-mono text-zinc-600 w-14 shrink-0">{label}</span>
            <div className="flex-1 h-1 bg-zinc-800 rounded-full overflow-hidden">
                <div
                    className={`h-full rounded-full ${color}`}
                    style={{ width: `${Math.min(value * 100, 100)}%` }}
                />
            </div>
            <span className="text-[9px] font-mono text-zinc-500 w-8 text-right">{value.toFixed(2)}</span>
        </div>
    );
}

export default function MemoryInspector({ memories, onDelete, onToggle, onFeedback, onRefresh }) {
    const [searchQuery, setSearchQuery] = useState('');

    const filtered = memories.filter(m =>
        m.text.toLowerCase().includes(searchQuery.toLowerCase())
    );

    return (
        <div className="flex flex-col h-full" data-testid="memory-inspector">
            {/* Header */}
            <div className="px-3 py-2 border-b border-zinc-800">
                <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-1.5">
                        <Database size={13} className="text-zinc-500" />
                        <span className="text-xs font-semibold text-zinc-300 font-heading">Memories</span>
                    </div>
                    <Badge variant="outline" className="text-[10px] px-1.5 py-0 border-zinc-700 text-zinc-500">
                        {memories.length}
                    </Badge>
                </div>
                <div className="relative">
                    <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-zinc-600" />
                    <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Search memories..."
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-7 pr-3 py-1.5 text-xs text-zinc-300 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                        data-testid="memory-search-input"
                    />
                </div>
            </div>

            {/* Memory list */}
            <ScrollArea className="flex-1">
                <div className="divide-y divide-zinc-800/50">
                    {filtered.length === 0 && (
                        <div className="p-6 text-center">
                            <p className="text-xs text-zinc-600">
                                {memories.length === 0 ? 'No memories stored yet' : 'No memories match your search'}
                            </p>
                        </div>
                    )}
                    {filtered.map((mem) => (
                        <div
                            key={mem.id}
                            className="memory-item p-3 hover:bg-zinc-800/30"
                            data-testid={`memory-list-item-${mem.id}`}
                        >
                            <div className="flex items-start justify-between gap-2 mb-2">
                                <p className="text-xs text-zinc-300 leading-relaxed flex-1">{mem.text}</p>
                                <div className="flex items-center gap-1 shrink-0">
                                    <Switch
                                        checked={mem.active}
                                        onCheckedChange={() => onToggle(mem.id)}
                                        className="scale-75 origin-right"
                                        data-testid={`memory-toggle-${mem.id}`}
                                    />
                                    <button
                                        onClick={() => onDelete(mem.id)}
                                        className="text-zinc-600 hover:text-red-400 transition-colors p-0.5"
                                        data-testid={`memory-delete-${mem.id}`}
                                    >
                                        <Trash2 size={12} />
                                    </button>
                                </div>
                            </div>

                            <div className="space-y-1">
                                <ScoreBar value={mem.relevance} color={mem.relevance >= 0.6 ? 'bg-green-400' : mem.relevance >= 0.3 ? 'bg-yellow-400' : 'bg-red-400'} label="relevance" />
                                <ScoreBar value={mem.recency} color={mem.recency >= 0.6 ? 'bg-green-400' : mem.recency >= 0.3 ? 'bg-yellow-400' : 'bg-red-400'} label="recency" />
                                <ScoreBar value={mem.frequency} color={mem.frequency >= 0.3 ? 'bg-green-400' : mem.frequency >= 0.1 ? 'bg-yellow-400' : 'bg-red-400'} label="frequency" />
                                <ScoreBar value={mem.feedback} color={mem.feedback >= 0.6 ? 'bg-green-400' : mem.feedback >= 0.3 ? 'bg-yellow-400' : 'bg-red-400'} label="feedback" />
                            </div>

                            <div className="flex items-center justify-between mt-2">
                                <div className="flex items-center gap-2">
                                    <Badge variant="outline" className={`text-[9px] px-1.5 py-0 font-mono ${mem.final_score >= 0.42 ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400' : 'border-zinc-600 text-zinc-500'}`}>
                                        score: {mem.final_score.toFixed(3)}
                                    </Badge>
                                    <span className="text-[9px] font-mono text-zinc-600">
                                        used {mem.usage_count}x
                                    </span>
                                </div>

                                {/* Feedback buttons */}
                                <div className="flex items-center gap-0.5">
                                    <button
                                        onClick={() => onFeedback(mem.id, 'up')}
                                        className={`p-1 rounded transition-colors ${
                                            mem.feedback >= 0.65
                                                ? 'text-emerald-400 bg-emerald-500/10'
                                                : 'text-zinc-600 hover:text-emerald-400 hover:bg-emerald-500/10'
                                        }`}
                                        data-testid={`memory-thumbs-up-${mem.id}`}
                                        title="Increase feedback score"
                                    >
                                        <ThumbsUp size={11} />
                                    </button>
                                    <button
                                        onClick={() => onFeedback(mem.id, 'down')}
                                        className={`p-1 rounded transition-colors ${
                                            mem.feedback <= 0.35
                                                ? 'text-red-400 bg-red-500/10'
                                                : 'text-zinc-600 hover:text-red-400 hover:bg-red-500/10'
                                        }`}
                                        data-testid={`memory-thumbs-down-${mem.id}`}
                                        title="Decrease feedback score"
                                    >
                                        <ThumbsDown size={11} />
                                    </button>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            </ScrollArea>
        </div>
    );
}
