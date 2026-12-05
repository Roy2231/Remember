"""Import a dataset into Remember through the V1 API.

    cd backend
    export MEMORY_API_URL=http://localhost:8001
    python -m connectors csv customers.csv --column notes --user-id user_42
    python -m connectors text notes.md --paragraphs --user-id me --dry-run

It talks to the HTTP API, so it works against a local or a deployed server and
the import obeys the same isolation rules as any other API call. Set
MEMORY_API_KEY to an agent's key to import into that agent's memory space.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

import connectors
from plugins import load_plugins

BATCH_SIZE = 50
MAX_MEMORY_LENGTH = 2000


def post_batch(api_url, api_key, user_id, batch):
    req = urllib.request.Request(
        f"{api_url.rstrip('/')}/api/v1/memories",
        data=json.dumps({"user_id": user_id, "memories": batch}).encode(),
        headers={"Content-Type": "application/json", **({"X-API-Key": api_key} if api_key else {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def run(argv=None, post=post_batch, out=sys.stdout):
    load_plugins()
    parser = argparse.ArgumentParser(prog="python -m connectors", description="Import a dataset as memories")
    parser.add_argument("source", help="connector name: " + ", ".join(sorted(connectors.sources())))
    parser.add_argument("location", help="file path (or whatever the connector expects)")
    parser.add_argument("--user-id", required=True, help="end user the memories belong to")
    parser.add_argument("--column", "--field", dest="fields", action="append",
                        help="column / field to use; repeat to combine several")
    parser.add_argument("--paragraphs", action="store_true", help="text source: split on blank lines")
    parser.add_argument("--limit", type=int, default=0, help="stop after this many memories")
    parser.add_argument("--dry-run", action="store_true", help="print what would be imported, send nothing")
    parser.add_argument("--api-url", default=os.environ.get("MEMORY_API_URL", ""))
    parser.add_argument("--api-key", default=os.environ.get("MEMORY_API_KEY", ""))
    args = parser.parse_args(argv)

    loader = connectors.get_source(args.source)
    if loader is None:
        parser.error(f"unknown source '{args.source}'. Available: {', '.join(sorted(connectors.sources()))}")
    if not args.dry_run and not args.api_url:
        parser.error("set MEMORY_API_URL (or pass --api-url)")

    read = stored = 0
    batch = []

    def flush():
        nonlocal stored, batch
        if not batch:
            return
        if args.dry_run:
            for text in batch:
                print(f"  + {text}", file=out)
        else:
            stored += post(args.api_url, args.api_key, args.user_id, batch).get("stored", 0)
        batch = []

    try:
        for text in loader(args.location, fields=args.fields, paragraphs=args.paragraphs):
            batch.append(text[:MAX_MEMORY_LENGTH])
            read += 1
            if len(batch) >= BATCH_SIZE:
                flush()
            if args.limit and read >= args.limit:
                break
        flush()
    except urllib.error.HTTPError as e:
        print(f"API error ({e.code}): {e.read().decode()[:300]}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"Import failed: {e}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"Dry run: {read} memories would be sent for user '{args.user_id}'", file=out)
    else:
        print(f"Read {read}, stored {stored} new memories for user '{args.user_id}' "
              f"({read - stored} duplicates or empty)", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(run())
