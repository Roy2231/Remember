import { useState } from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Database, Copy, Check, Server, HardDrive } from 'lucide-react';

function CodeBlock({ code, title }) {
    const [copied, setCopied] = useState(false);
    const handleCopy = () => {
        const el = document.createElement('textarea');
        el.value = code;
        document.body.appendChild(el);
        el.select();
        document.execCommand('copy');
        document.body.removeChild(el);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };
    return (
        <div className="rounded-md border border-zinc-800 overflow-hidden my-2">
            {title && (
                <div className="flex items-center justify-between px-3 py-1 bg-zinc-900/80 border-b border-zinc-800">
                    <span className="text-[10px] font-mono text-zinc-500">{title}</span>
                    <button onClick={handleCopy} className="text-zinc-600 hover:text-zinc-300 transition-colors">
                        {copied ? <Check size={11} /> : <Copy size={11} />}
                    </button>
                </div>
            )}
            <pre className="p-3 text-[10px] font-mono text-zinc-300 leading-relaxed overflow-x-auto bg-zinc-950 whitespace-pre-wrap">{code}</pre>
        </div>
    );
}

const DB_CONFIGS = [
    {
        id: 'postgresql',
        name: 'PostgreSQL',
        color: 'text-blue-400 border-blue-500/20 bg-blue-500/5',
        badge: 'Relational',
        badgeColor: 'border-blue-500/30 text-blue-400',
        desc: 'Use PostgreSQL with pgvector extension for production vector search + metadata storage.',
        envVars: `MEMORY_DB_TYPE=postgresql
MEMORY_DB_URL=postgresql://user:pass@host:5432/memorydb
MEMORY_VECTOR_TABLE=memory_vectors
MEMORY_META_TABLE=memory_metadata`,
        adapterCode: `# PostgreSQL Adapter Config
{
  "type": "postgresql",
  "connection": "$MEMORY_DB_URL",
  "vector_extension": "pgvector",
  "tables": {
    "memories": "memory_vectors",
    "metadata": "memory_metadata",
    "users": "memory_users"
  },
  "vector_dimensions": 1536
}`,
    },
    {
        id: 'mysql',
        name: 'MySQL',
        color: 'text-orange-400 border-orange-500/20 bg-orange-500/5',
        badge: 'Relational',
        badgeColor: 'border-orange-500/30 text-orange-400',
        desc: 'MySQL for metadata and scoring, paired with an external vector store for similarity search.',
        envVars: `MEMORY_DB_TYPE=mysql
MEMORY_DB_URL=mysql://user:pass@host:3306/memorydb
MEMORY_META_TABLE=memory_metadata
MEMORY_VECTOR_BACKEND=pinecone`,
        adapterCode: `# MySQL Adapter Config
{
  "type": "mysql",
  "connection": "$MEMORY_DB_URL",
  "tables": {
    "metadata": "memory_metadata",
    "users": "memory_users",
    "scores": "memory_scores"
  },
  "vector_backend": "pinecone"
}`,
    },
    {
        id: 'mongodb',
        name: 'MongoDB',
        color: 'text-emerald-400 border-emerald-500/20 bg-emerald-500/5',
        badge: 'Document',
        badgeColor: 'border-emerald-500/30 text-emerald-400',
        desc: 'Use your own MongoDB instance with Atlas Vector Search for unified memory storage.',
        envVars: `MEMORY_DB_TYPE=mongodb
MEMORY_DB_URL=mongodb+srv://user:pass@cluster.mongodb.net/memorydb
MEMORY_COLLECTION=memories
MEMORY_VECTOR_INDEX=vector_index`,
        adapterCode: `# MongoDB Atlas Adapter Config
{
  "type": "mongodb",
  "connection": "$MEMORY_DB_URL",
  "database": "memorydb",
  "collections": {
    "memories": "memories",
    "users": "users",
    "executions": "executions"
  },
  "vector_search": {
    "index": "vector_index",
    "dimensions": 1536
  }
}`,
    },
    {
        id: 'pinecone',
        name: 'Pinecone',
        color: 'text-cyan-400 border-cyan-500/20 bg-cyan-500/5',
        badge: 'Vector DB',
        badgeColor: 'border-cyan-500/30 text-cyan-400',
        desc: 'Production-grade vector database for high-performance similarity search at scale.',
        envVars: `MEMORY_VECTOR_TYPE=pinecone
PINECONE_API_KEY=your-pinecone-key
PINECONE_INDEX=memory-index
PINECONE_ENVIRONMENT=us-east-1`,
        adapterCode: `# Pinecone Adapter Config
{
  "type": "pinecone",
  "api_key": "$PINECONE_API_KEY",
  "index": "memory-index",
  "environment": "us-east-1",
  "namespace": "user_memories",
  "metric": "cosine",
  "dimensions": 1536
}`,
    },
    {
        id: 'weaviate',
        name: 'Weaviate',
        color: 'text-rose-400 border-rose-500/20 bg-rose-500/5',
        badge: 'Vector DB',
        badgeColor: 'border-rose-500/30 text-rose-400',
        desc: 'Open-source vector database with built-in vectorization and hybrid search capabilities.',
        envVars: `MEMORY_VECTOR_TYPE=weaviate
WEAVIATE_URL=http://localhost:8080
WEAVIATE_API_KEY=your-weaviate-key
WEAVIATE_CLASS=UserMemory`,
        adapterCode: `# Weaviate Adapter Config
{
  "type": "weaviate",
  "url": "$WEAVIATE_URL",
  "api_key": "$WEAVIATE_API_KEY",
  "class_name": "UserMemory",
  "vectorizer": "text2vec-openai",
  "properties": ["text", "user_id", "score", "feedback"]
}`,
    },
    {
        id: 'chromadb',
        name: 'ChromaDB',
        color: 'text-amber-400 border-amber-500/20 bg-amber-500/5',
        badge: 'Vector DB',
        badgeColor: 'border-amber-500/30 text-amber-400',
        desc: 'Lightweight, open-source embedding database. Great for local development and prototyping.',
        envVars: `MEMORY_VECTOR_TYPE=chromadb
CHROMA_HOST=localhost
CHROMA_PORT=8000
CHROMA_COLLECTION=user_memories`,
        adapterCode: `# ChromaDB Adapter Config
{
  "type": "chromadb",
  "host": "$CHROMA_HOST",
  "port": 8000,
  "collection": "user_memories",
  "embedding_function": "openai",
  "distance_fn": "cosine"
}`,
    },
];

export default function ConnectDatabase() {
    const [selectedDb, setSelectedDb] = useState('postgresql');
    const db = DB_CONFIGS.find(d => d.id === selectedDb);

    return (
        <ScrollArea className="h-full" data-testid="connect-database">
            <div className="max-w-4xl mx-auto p-6">
                <div className="mb-6">
                    <div className="flex items-center gap-2 mb-1">
                        <Server size={16} className="text-blue-400" />
                        <h2 className="text-sm font-heading font-semibold text-zinc-200">Connect Your Database</h2>
                    </div>
                    <p className="text-xs text-zinc-500 leading-relaxed">
                        Swap the default in-memory store with your production database. Configure a vector database for similarity search
                        and a metadata store for scores, feedback, and usage tracking.
                    </p>
                </div>

                {/* Database cards grid */}
                <div className="grid grid-cols-2 lg:grid-cols-3 gap-2 mb-6">
                    {DB_CONFIGS.map(d => (
                        <button
                            key={d.id}
                            onClick={() => setSelectedDb(d.id)}
                            className={`text-left p-3 rounded-md border transition-all ${
                                selectedDb === d.id
                                    ? d.color + ' ring-1 ring-offset-0'
                                    : 'border-zinc-800 bg-zinc-900/50 hover:bg-zinc-900 hover:border-zinc-700'
                            }`}
                            data-testid={`db-card-${d.id}`}
                        >
                            <div className="flex items-center justify-between mb-1">
                                <span className={`text-xs font-semibold ${selectedDb === d.id ? '' : 'text-zinc-300'}`}>{d.name}</span>
                                <Badge variant="outline" className={`text-[8px] px-1 py-0 ${selectedDb === d.id ? d.badgeColor : 'border-zinc-700 text-zinc-600'}`}>
                                    {d.badge}
                                </Badge>
                            </div>
                            <p className="text-[10px] text-zinc-500 leading-relaxed line-clamp-2">{d.desc}</p>
                        </button>
                    ))}
                </div>

                {/* Selected database config */}
                {db && (
                    <div className="space-y-4">
                        <div className={`p-4 rounded-md border ${db.color}`}>
                            <h3 className="text-sm font-semibold text-zinc-200 mb-1">{db.name} Configuration</h3>
                            <p className="text-[10px] text-zinc-500">{db.desc}</p>
                        </div>

                        <Tabs defaultValue="env" className="w-full">
                            <TabsList className="bg-zinc-900 border border-zinc-800 rounded-md p-0.5 w-full">
                                <TabsTrigger value="env" className="flex-1 text-[11px] data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="db-tab-env">
                                    Environment Variables
                                </TabsTrigger>
                                <TabsTrigger value="adapter" className="flex-1 text-[11px] data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="db-tab-adapter">
                                    Adapter Config
                                </TabsTrigger>
                            </TabsList>
                            <TabsContent value="env" className="mt-3">
                                <CodeBlock title=".env" code={db.envVars} />
                            </TabsContent>
                            <TabsContent value="adapter" className="mt-3">
                                <CodeBlock title="adapter_config.json" code={db.adapterCode} />
                            </TabsContent>
                        </Tabs>

                        <div className="p-3 bg-zinc-900/50 border border-zinc-800 rounded-md">
                            <p className="text-[10px] tracking-[0.12em] uppercase font-semibold text-zinc-500 mb-2">Usage with Memory Hook</p>
                            <CodeBlock title="Terminal" code={`# Pass database config to the memory hook
export MEMORY_API_URL="your-api-url"
export MEMORY_API_KEY="mk_live_..."
export MEMORY_USER_ID="my_project"

# The hook will use your configured database backend
python memory_hook.py serve`} />
                        </div>
                    </div>
                )}
            </div>
        </ScrollArea>
    );
}
