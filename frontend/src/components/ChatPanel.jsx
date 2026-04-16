import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Eye, Database, Plus, ChevronDown, X, FlaskConical } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

export default function ChatPanel({
    messages, onSendMessage, onViewExecution, loading,
    sessionId, sessions, onSwitchSession, onNewSession, onDeleteSession,
}) {
    const [input, setInput] = useState('');
    const [sessionOpen, setSessionOpen] = useState(false);
    const scrollRef = useRef(null);

    useEffect(() => {
        if (scrollRef.current) {
            const viewport = scrollRef.current.querySelector('[data-radix-scroll-area-viewport]');
            if (viewport) viewport.scrollTop = viewport.scrollHeight;
        }
    }, [messages]);

    const handleSend = () => {
        const trimmed = input.trim();
        if (!trimmed || loading) return;
        onSendMessage(trimmed);
        setInput('');
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const currentSession = sessions.find(s => s.id === sessionId);

    return (
        <div className="flex flex-col h-full" data-testid="chat-panel">
            {/* Header with session selector */}
            <div className="px-3 py-2.5 border-b border-zinc-800">
                <Popover open={sessionOpen} onOpenChange={setSessionOpen}>
                    <PopoverTrigger asChild>
                        <button
                            className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-md bg-zinc-900 border border-zinc-800 hover:border-zinc-700 transition-colors"
                            data-testid="session-selector-trigger"
                        >
                            <div className="flex items-center gap-2 min-w-0">
                                <FlaskConical size={13} className="text-zinc-500 shrink-0" />
                                <span className="text-xs font-medium text-zinc-300 truncate">
                                    {currentSession?.name || 'No session'}
                                </span>
                            </div>
                            <ChevronDown size={13} className="text-zinc-600 shrink-0" />
                        </button>
                    </PopoverTrigger>
                    <PopoverContent
                        className="w-[288px] p-0 bg-zinc-900 border-zinc-800"
                        align="start"
                        sideOffset={4}
                    >
                        <div className="p-2 border-b border-zinc-800 flex items-center justify-between">
                            <span className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500">Sessions</span>
                            <Button
                                size="sm"
                                variant="ghost"
                                className="h-6 px-2 text-[10px] text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
                                onClick={() => { onNewSession(); setSessionOpen(false); }}
                                data-testid="new-session-button"
                            >
                                <Plus size={11} className="mr-1" />
                                New
                            </Button>
                        </div>
                        <ScrollArea className="max-h-[240px]">
                            <div className="py-1">
                                {sessions.length === 0 && (
                                    <p className="text-xs text-zinc-600 text-center py-4">No sessions yet</p>
                                )}
                                {sessions.map(s => (
                                    <div
                                        key={s.id}
                                        className={`group flex items-center justify-between px-3 py-2 cursor-pointer transition-colors ${
                                            s.id === sessionId
                                                ? 'bg-zinc-800/60 text-zinc-200'
                                                : 'text-zinc-400 hover:bg-zinc-800/30 hover:text-zinc-300'
                                        }`}
                                        onClick={() => { onSwitchSession(s.id); setSessionOpen(false); }}
                                        data-testid={`session-item-${s.id}`}
                                    >
                                        <div className="flex items-center gap-2 min-w-0">
                                            <FlaskConical size={11} className="shrink-0" />
                                            <span className="text-xs truncate">{s.name}</span>
                                            <span className="text-[9px] font-mono text-zinc-600">{s.message_count || 0}msg</span>
                                        </div>
                                        <button
                                            className="opacity-0 group-hover:opacity-100 text-zinc-600 hover:text-red-400 transition-all p-0.5"
                                            onClick={(e) => { e.stopPropagation(); onDeleteSession(s.id); }}
                                            data-testid={`delete-session-${s.id}`}
                                        >
                                            <X size={11} />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </ScrollArea>
                    </PopoverContent>
                </Popover>
            </div>

            {/* Messages */}
            <ScrollArea className="flex-1" ref={scrollRef}>
                <div className="p-3 space-y-3">
                    {messages.length === 0 && (
                        <div className="flex items-center justify-center h-40">
                            <p className="text-xs text-zinc-600">Try the memory layer — send a message to see it in action</p>
                        </div>
                    )}
                    {messages.map((msg) => (
                        <div key={msg.id} className="chat-msg space-y-2">
                            {/* User message */}
                            <div className="flex justify-end">
                                <div className="bg-zinc-800 text-zinc-100 text-sm px-3 py-2 rounded-md max-w-[85%]" data-testid={`user-msg-${msg.id}`}>
                                    {msg.message}
                                </div>
                            </div>
                            {/* AI response or loading */}
                            {msg.pending && !msg.response ? (
                                <div className="flex justify-start">
                                    <div className="border-l-2 border-blue-500/40 pl-3">
                                        <div className="flex items-center gap-2 text-xs text-zinc-500">
                                            <Loader2 size={12} className="animate-spin text-blue-400" />
                                            <span>Processing pipeline...</span>
                                        </div>
                                    </div>
                                </div>
                            ) : msg.response && (
                                <div className="flex justify-start">
                                    <div className="border-l-2 border-zinc-600 pl-3 max-w-[90%]">
                                        <p className="text-sm text-zinc-300 leading-relaxed" data-testid={`ai-msg-${msg.id}`}>
                                            {msg.response}
                                        </p>
                                        <div className="flex flex-wrap items-center gap-1.5 mt-2">
                                            {msg.used_memories && msg.used_memories.length > 0 && (
                                                <Badge className="text-[10px] px-1.5 py-0 border-blue-500/30 bg-blue-500/10 text-blue-400 cursor-default" variant="outline">
                                                    <Database size={9} className="mr-1" />
                                                    {msg.used_memories.length} memories used
                                                </Badge>
                                            )}
                                            {msg.execution_id && (
                                                <Badge
                                                    className="text-[10px] px-1.5 py-0 border-zinc-600 bg-transparent text-zinc-500 cursor-pointer hover:text-zinc-300 hover:border-zinc-500 transition-colors"
                                                    variant="outline"
                                                    onClick={() => onViewExecution(msg.execution_id)}
                                                    data-testid={`view-exec-${msg.id}`}
                                                >
                                                    <Eye size={9} className="mr-1" />
                                                    trace
                                                </Badge>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    ))}
                    {loading && messages.length === 0 && (
                        <div className="flex justify-start">
                            <div className="border-l-2 border-blue-500/40 pl-3">
                                <div className="flex items-center gap-2 text-xs text-zinc-500">
                                    <Loader2 size={12} className="animate-spin text-blue-400" />
                                    <span>Processing pipeline...</span>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </ScrollArea>

            {/* Input */}
            <div className="p-3 border-t border-zinc-800">
                <div className="flex gap-2">
                    <textarea
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Type a message..."
                        rows={1}
                        className="flex-1 bg-zinc-900 border border-zinc-800 rounded-md px-3 py-2 text-sm text-zinc-200 placeholder:text-zinc-600 resize-none focus:outline-none focus:ring-1 focus:ring-zinc-600 focus:border-zinc-600"
                        data-testid="chat-input"
                        disabled={loading}
                    />
                    <Button
                        size="sm"
                        onClick={handleSend}
                        disabled={!input.trim() || loading}
                        className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 h-auto px-3"
                        data-testid="chat-submit-button"
                    >
                        {loading ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
                    </Button>
                </div>
            </div>
        </div>
    );
}
