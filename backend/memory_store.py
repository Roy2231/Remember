"""Where memories are kept: tables in the local SQLite file.

Memories live in the same file as everything else (``DATABASE_PATH``), so all
of a person's data stays on the machine that runs Remember and there is no
separate service to install.

The store is a small key-value layer. Each memory is a record of named fields
(``memory:<id>``), and sets of memory ids (``user:<id>:memories`` and so on)
say which memories belong to which user, agent or session. ``pipeline()``
groups several operations into one transaction.
"""
import sqlite3
import threading

__all__ = ["MemoryStore", "StoreError"]

StoreError = sqlite3.Error


class MemoryStore:
    def __init__(self, path=":memory:"):
        self.path = str(path)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        if self.path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memory_fields "
            "(key TEXT NOT NULL, field TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY (key, field)) WITHOUT ROWID")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memory_sets "
            "(name TEXT NOT NULL, member TEXT NOT NULL, PRIMARY KEY (name, member)) WITHOUT ROWID")

    def _transaction(self, operations):
        """Run [(method name, args, kwargs)] as one transaction and return each result."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                results = [getattr(self, "_" + name)(*args, **kwargs) for name, args, kwargs in operations]
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            self._conn.execute("COMMIT")
            return results

    # ── Records ──

    def _hgetall(self, key):
        return dict(self._conn.execute("SELECT field, value FROM memory_fields WHERE key = ?", (key,)).fetchall())

    def _hget(self, key, field):
        row = self._conn.execute(
            "SELECT value FROM memory_fields WHERE key = ? AND field = ?", (key, field)).fetchone()
        return row[0] if row else None

    def _hset(self, key, field=None, value=None, mapping=None):
        items = dict(mapping or {})
        if field is not None:
            items[field] = value
        self._conn.executemany(
            "INSERT INTO memory_fields (key, field, value) VALUES (?, ?, ?) "
            "ON CONFLICT (key, field) DO UPDATE SET value = excluded.value",
            [(key, f, str(v)) for f, v in items.items()])
        return len(items)

    def _hincrby(self, key, field, amount=1):
        new = int(self._hget(key, field) or 0) + amount
        self._hset(key, field, new)
        return new

    def _delete(self, key):
        return self._conn.execute("DELETE FROM memory_fields WHERE key = ?", (key,)).rowcount

    # ── Sets of ids ──

    def _smembers(self, name):
        return {row[0] for row in self._conn.execute("SELECT member FROM memory_sets WHERE name = ?", (name,))}

    def _scard(self, name):
        return self._conn.execute("SELECT COUNT(*) FROM memory_sets WHERE name = ?", (name,)).fetchone()[0]

    def _sadd(self, name, *members):
        self._conn.executemany(
            "INSERT OR IGNORE INTO memory_sets (name, member) VALUES (?, ?)", [(name, m) for m in members])

    def _srem(self, name, *members):
        self._conn.executemany(
            "DELETE FROM memory_sets WHERE name = ? AND member = ?", [(name, m) for m in members])

    def delete_prefix(self, prefix):
        """Remove every record and set whose name starts with ``prefix``."""
        if not prefix:
            raise ValueError("A prefix is required")
        # A range instead of LIKE, so characters in the prefix are never treated as wildcards.
        bounds = (prefix, prefix[:-1] + chr(ord(prefix[-1]) + 1))
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._conn.execute("DELETE FROM memory_fields WHERE key >= ? AND key < ?", bounds)
                self._conn.execute("DELETE FROM memory_sets WHERE name >= ? AND name < ?", bounds)
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            self._conn.execute("COMMIT")

    def pipeline(self):
        """Queue operations, then run them together with ``execute()``."""
        return _Pipeline(self)

    def close(self):
        with self._lock:
            self._conn.close()


_OPERATIONS = ("hgetall", "hget", "hset", "hincrby", "delete", "smembers", "scard", "sadd", "srem")


def _direct(name):
    def call(self, *args, **kwargs):
        return self._transaction([(name, args, kwargs)])[0]
    call.__name__ = name
    return call


def _queued(name):
    def call(self, *args, **kwargs):
        self._operations.append((name, args, kwargs))
        return self
    call.__name__ = name
    return call


class _Pipeline:
    def __init__(self, store):
        self._store = store
        self._operations = []

    def execute(self):
        operations, self._operations = self._operations, []
        return self._store._transaction(operations) if operations else []


for _name in _OPERATIONS:
    setattr(MemoryStore, _name, _direct(_name))
    setattr(_Pipeline, _name, _queued(_name))
