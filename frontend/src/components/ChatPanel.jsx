import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Eye, Database } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';

export default function ChatPanel({ messages, onSendMessage, onViewExecution, loading, sessionId }) {
    const [input, setInput] = useState('');
    const scrollRef = useRef(null);
    const inputRef = useRef(null);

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

    return (
        <div className="flex flex-col h-full" data-testid="chat-panel">
            {/* Header */}
            <div className="px-4 py-3 border-b border-zinc-800">
                <h2 className="text-sm font-semibold text-zinc-200 font-heading tracking-tight">Chat</h2>
                <p className="text-[10px] text-zinc-600 font-mono mt-0.5">session: {sessionId?.slice(0, 8)}...</p>
            </div>

            {/* Messages */}
            <ScrollArea className="flex-1" ref={scrollRef}>
                <div className="p-3 space-y-3">
                    {messages.length === 0 && (
                        <div className="flex items-center justify-center h-40">
                            <p className="text-xs text-zinc-600">Start a conversation to build memories</p>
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
                                        {/* Memory badges */}
                                        <div className="flex flex-wrap items-center gap-1.5 mt-2">
                                            {msg.used_memories && msg.used_memories.length > 0 && (
                                                <Badge
                                                    className="text-[10px] px-1.5 py-0 border-blue-500/30 bg-blue-500/10 text-blue-400 cursor-default"
                                                    variant="outline"
                                                >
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
                        ref={inputRef}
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
