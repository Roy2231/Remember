import { Link } from 'react-router-dom';
import { PUBLIC_API_URL } from '@/lib/api';
import { Card, CodeBlock, Page, PageHeader } from '@/components/ui';

const SOURCES = [
    { name: 'csv', what: 'One memory per row, from the column you choose', example: 'python -m connectors csv customers.csv --column notes --user-id user_42' },
    { name: 'jsonl', what: 'One memory per line, from a field of each object', example: 'python -m connectors jsonl events.jsonl --field summary --user-id user_42' },
    { name: 'json', what: 'A list of strings or objects', example: 'python -m connectors json facts.json --field fact --user-id user_42' },
    { name: 'text', what: 'Plain text or Markdown, one memory per line or paragraph', example: 'python -m connectors text handbook.md --paragraphs --user-id team' },
];

export default function ImportData() {
    const setup = `cd backend
export MEMORY_API_URL=${PUBLIC_API_URL}
export MEMORY_API_KEY=ak_...             # optional: an agent's key`;

    const custom = `# my_remember_plugin.py
import connectors

def load_postgres(location, fields=None, **options):
    """One memory per row of a query."""
    import psycopg
    with psycopg.connect(location) as conn:
        for (text,) in conn.execute("SELECT note FROM customer_notes"):
            yield text

connectors.register_source("postgres", load_postgres)`;

    return (
        <Page>
            <PageHeader title="Import data" description="Load what you already know about your users as memories. The import tool runs on your machine and sends data through the API, so the usual isolation rules apply." />

            <ol className="space-y-6">
                <li>
                    <h2 className="mb-2 text-base font-semibold">1. Point the tool at this server</h2>
                    <CodeBlock title="shell" code={setup} />
                    <p className="mt-2 text-sm text-muted">No key yet? <Link to="/keys" className="font-medium text-accent-text hover:underline">Create one</Link>.</p>
                </li>

                <li>
                    <h2 className="mb-2 text-base font-semibold">2. Pick a source</h2>
                    <div className="grid gap-3 sm:grid-cols-2">
                        {SOURCES.map((s) => (
                            <Card key={s.name} className="p-4">
                                <div className="font-mono text-sm font-semibold">{s.name}</div>
                                <p className="mt-0.5 text-sm text-muted">{s.what}</p>
                                <pre className="mt-3 overflow-x-auto rounded-md bg-sunken p-2.5 text-xs leading-relaxed"><code>{s.example}</code></pre>
                            </Card>
                        ))}
                    </div>
                    <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-muted">
                        <li>Add <code className="text-ink">--dry-run</code> to preview what would be sent without storing anything.</li>
                        <li>Repeat <code className="text-ink">--column</code> to combine fields into one memory, such as “name: Ada; plan: pro”.</li>
                        <li>Exact duplicates for the same user are skipped, so running an import twice is safe.</li>
                        <li>Each row is stored as written. Choose a column that holds a complete fact on its own.</li>
                    </ul>
                </li>

                <li>
                    <h2 className="mb-2 text-base font-semibold">3. Or connect your own source</h2>
                    <p className="mb-2 text-sm text-muted">
                        A connector is a function that yields text. Register it from a module, then load it with <code className="text-ink">REMEMBER_PLUGINS=my_remember_plugin</code>.
                    </p>
                    <CodeBlock title="my_remember_plugin.py" code={custom} />
                    <p className="mt-2 text-sm text-muted">
                        Full guide: <a href="https://github.com/Roy2231/remember/blob/main/docs/extending.md" className="font-medium text-accent-text hover:underline">docs/extending.md</a>
                    </p>
                </li>
            </ol>
        </Page>
    );
}
