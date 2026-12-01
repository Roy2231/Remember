"""Data-source connectors: turn your own data into memories.

A connector is a function ``load(location, **options)`` that yields text
snippets, one per memory. Register it under a name and the import CLI can use it:

    python -m connectors csv customers.csv --column notes --user-id user_42

Built in: ``text``, ``csv``, ``jsonl``, ``json``. Add your own with
``register_source`` from a plugin (see docs/extending.md).
"""
import csv
import json

_sources = {}


def register_source(name, loader, description=""):
    """Register ``loader(location, **options) -> iterable[str]`` under ``name``."""
    _sources[name] = {"loader": loader, "description": description or (loader.__doc__ or "").strip()}
    return loader


def get_source(name):
    entry = _sources.get(name)
    return entry["loader"] if entry else None


def sources():
    return {name: entry["description"] for name, entry in _sources.items()}


def _pick(record, fields):
    """Render the chosen fields of a record as one memory string."""
    if not isinstance(record, dict):
        return str(record).strip()
    if not fields:
        fields = list(record)
    if len(fields) == 1:
        value = record.get(fields[0])
        return "" if value is None else str(value).strip()
    parts = [f"{f}: {record[f]}" for f in fields if record.get(f) not in (None, "")]
    return "; ".join(parts)


def load_text(location, paragraphs=False, **_):
    """Plain text or Markdown: one memory per line (or per blank-line-separated paragraph)."""
    with open(location, encoding="utf-8") as f:
        content = f.read()
    chunks = content.split("\n\n") if paragraphs else content.splitlines()
    for chunk in chunks:
        chunk = " ".join(chunk.split())
        if chunk:
            yield chunk


def load_csv(location, fields=None, **_):
    """CSV with a header row: one memory per row, from the chosen column(s)."""
    with open(location, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            text = _pick(row, fields)
            if text:
                yield text


def load_jsonl(location, fields=None, **_):
    """JSON Lines: one memory per line, from the chosen field(s) of each object."""
    with open(location, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                text = _pick(json.loads(line), fields)
                if text:
                    yield text


def load_json(location, fields=None, **_):
    """A JSON file holding a list of strings or objects."""
    with open(location, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("JSON source must be a list of strings or objects")
    for item in data:
        text = _pick(item, fields)
        if text:
            yield text


register_source("text", load_text)
register_source("csv", load_csv)
register_source("jsonl", load_jsonl)
register_source("json", load_json)
