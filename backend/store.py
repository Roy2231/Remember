"""A small document store on SQLite.

Agents, API keys, sessions and traces live here. SQLite ships with
Python, so there is no database server to install or run: the whole store is
one file (``DATABASE_PATH``), or ``:memory:`` for tests and the demo.

Each collection is a table of JSON documents. The query API is deliberately
tiny, covering only what the app uses:

    db = Database("remember.db")
    await db.agents.insert_one({"id": "a1", "owner_id": "u1"})
    await db.agents.find({"owner_id": "u1"}).sort("created_at", -1).to_list(50)
    await db.agents.update_one({"id": "a1"}, {"$set": {"name": "Helper"}})

Filters match fields by equality, or with ``{"$in": [...]}``, ``{"$lt": value}`` and
``{"$contains": "text"}`` (case-insensitive substring). Updates accept
``$set``, ``$inc`` and ``$setOnInsert``. Every document has a string ``_id``.
"""
import asyncio
import json
import re
import sqlite3
import threading
import uuid

__all__ = ["Database", "Collection", "DuplicateKeyError"]

_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class DuplicateKeyError(Exception):
    """An insert or update broke a unique index."""


def _check_name(name):
    if not _NAME.match(name):
        raise ValueError(f"Invalid collection or field name: {name!r}")
    return name


def _column(field):
    return "_id" if field == "_id" else f"json_extract(doc, '$.{_check_name(field)}')"


def _bind(value):
    # json_extract returns JSON booleans as 1/0.
    return int(value) if isinstance(value, bool) else value


def _where(query):
    """Translate a filter dict into a SQL WHERE clause and its parameters."""
    clauses, params = [], []
    for field, cond in (query or {}).items():
        col = _column(field)
        if isinstance(cond, dict):
            for op, arg in cond.items():
                if op == "$in":
                    values = [_bind(v) for v in arg]
                    if not values:
                        clauses.append("0")
                        continue
                    clauses.append(f"{col} IN ({','.join('?' * len(values))})")
                    params.extend(values)
                elif op == "$lt":
                    clauses.append(f"{col} < ?")
                    params.append(_bind(arg))
                elif op == "$contains":
                    clauses.append(f"instr(lower({col}), lower(?)) > 0")
                    params.append(str(arg))
                else:
                    raise ValueError(f"Unsupported filter operator: {op}")
        elif cond is None:
            clauses.append(f"{col} IS NULL")
        else:
            clauses.append(f"{col} = ?")
            params.append(_bind(cond))
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def _project(doc, projection):
    if not projection:
        return doc
    include = [k for k, v in projection.items() if v and k != "_id"]
    if include:
        out = {k: doc[k] for k in include if k in doc}
        if projection.get("_id", 1):
            out["_id"] = doc["_id"]
        return out
    return {k: v for k, v in doc.items() if projection.get(k, 1)}


def _check_update(update):
    for op in update:
        if op not in ("$set", "$inc", "$setOnInsert"):
            raise ValueError(f"Unsupported update operator: {op}")


def _apply(doc, update, inserting=False):
    if inserting:
        doc.update(update.get("$setOnInsert", {}))
    doc.update(update.get("$set", {}))
    for field, amount in update.get("$inc", {}).items():
        doc[field] = (doc.get(field) or 0) + amount
    return doc


class UpdateResult:
    def __init__(self, matched_count=0, upserted_id=None):
        self.matched_count = matched_count
        self.modified_count = matched_count
        self.upserted_id = upserted_id


class DeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class InsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class Cursor:
    """The result of ``find``: chain ``sort`` and ``limit``, then ``await to_list()``."""

    def __init__(self, collection, query, projection):
        self._collection = collection
        self._query = query
        self._projection = projection
        self._sort = None
        self._limit = None

    def sort(self, field, direction=1):
        self._sort = (field, direction)
        return self

    def limit(self, n):
        self._limit = n
        return self

    async def to_list(self, length=None):
        limit = length if self._limit is None else (self._limit if length is None else min(length, self._limit))
        return await self._collection._run(
            self._collection._find, self._query, self._projection, self._sort, limit)


class Collection:
    def __init__(self, database, name):
        self._db = database
        self._table = _check_name(name)

    async def _run(self, fn, *args):
        return await asyncio.to_thread(self._db._transaction, fn, *args)

    # ── Synchronous workers. Each runs inside one transaction. ──

    def _find(self, conn, query, projection=None, sort=None, limit=None):
        where, params = _where(query)
        sql = f"SELECT _id, doc FROM {self._table}{where}"
        if sort:
            sql += f" ORDER BY {_column(sort[0])} {'DESC' if sort[1] < 0 else 'ASC'}"
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        docs = []
        for _id, raw in conn.execute(sql, params):
            doc = json.loads(raw)
            doc["_id"] = _id
            docs.append(_project(doc, projection))
        return docs

    def _write(self, conn, doc, insert=False):
        body = json.dumps({k: v for k, v in doc.items() if k != "_id"})
        try:
            if insert:
                conn.execute(f"INSERT INTO {self._table} (_id, doc) VALUES (?, ?)", (doc["_id"], body))
            else:
                conn.execute(f"UPDATE {self._table} SET doc = ? WHERE _id = ?", (body, doc["_id"]))
        except sqlite3.IntegrityError as e:
            raise DuplicateKeyError(str(e)) from e

    def _insert(self, conn, doc):
        doc = dict(doc)
        doc["_id"] = str(doc.get("_id") or uuid.uuid4().hex)
        self._write(conn, doc, insert=True)
        return InsertResult(doc["_id"])

    def _update(self, conn, query, update, upsert=False, many=False):
        _check_update(update)
        docs = self._find(conn, query, limit=None if many else 1)
        for doc in docs:
            self._write(conn, _apply(doc, update))
        if docs or not upsert:
            return UpdateResult(len(docs))
        new = {k: v for k, v in query.items() if not isinstance(v, dict)}
        return UpdateResult(0, self._insert(conn, _apply(new, update, inserting=True)).inserted_id)

    def _find_and_update(self, conn, query, update, projection):
        _check_update(update)
        docs = self._find(conn, query, limit=1)
        if not docs:
            return None
        before = dict(docs[0])
        self._write(conn, _apply(docs[0], update))
        return _project(before, projection)

    def _delete(self, conn, query, many=False):
        where, params = _where(query)
        if many:
            sql = f"DELETE FROM {self._table}{where}"
        else:
            sql = f"DELETE FROM {self._table} WHERE rowid IN (SELECT rowid FROM {self._table}{where} LIMIT 1)"
        return DeleteResult(conn.execute(sql, params).rowcount)

    def _count(self, conn, query):
        where, params = _where(query)
        return conn.execute(f"SELECT COUNT(*) FROM {self._table}{where}", params).fetchone()[0]

    def _sum(self, conn, field, query):
        where, params = _where(query)
        return conn.execute(
            f"SELECT COALESCE(SUM({_column(field)}), 0) FROM {self._table}{where}", params).fetchone()[0]

    def _index(self, conn, fields, unique):
        fields = [fields] if isinstance(fields, str) else list(fields)
        name = f"idx_{self._table}_{'_'.join(_check_name(f) for f in fields)}"
        try:
            conn.execute(
                f"CREATE {'UNIQUE ' if unique else ''}INDEX IF NOT EXISTS {name} "
                f"ON {self._table} ({', '.join(_column(f) for f in fields)})")
        except sqlite3.IntegrityError as e:
            raise DuplicateKeyError(str(e)) from e

    # ── Public async API ──

    def find(self, query=None, projection=None):
        return Cursor(self, query, projection)

    async def find_one(self, query=None, projection=None):
        docs = await self._run(self._find, query, projection, None, 1)
        return docs[0] if docs else None

    async def insert_one(self, doc):
        return await self._run(self._insert, doc)

    async def update_one(self, query, update, upsert=False):
        return await self._run(self._update, query, update, upsert, False)

    async def update_many(self, query, update):
        return await self._run(self._update, query, update, False, True)

    async def find_one_and_update(self, query, update, projection=None):
        """Update one document and return it as it was before the update."""
        return await self._run(self._find_and_update, query, update, projection)

    async def delete_one(self, query):
        return await self._run(self._delete, query, False)

    async def delete_many(self, query):
        return await self._run(self._delete, query, True)

    async def count_documents(self, query=None):
        return await self._run(self._count, query)

    async def sum(self, field, query=None):
        """Total of a numeric field across matching documents."""
        return await self._run(self._sum, field, query)

    async def create_index(self, fields, unique=False):
        await self._run(self._index, fields, unique)


class Database:
    """All collections in one SQLite file. Access a collection as an attribute: ``db.agents``."""

    def __init__(self, path=":memory:"):
        self.path = str(path)
        self._lock = threading.Lock()
        self._tables = set()
        self._collections = {}
        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        if self.path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]

    def __getitem__(self, name):
        if name not in self._collections:
            self._collections[name] = Collection(self, name)
        return self._collections[name]

    def _transaction(self, fn, *args):
        table = fn.__self__._table
        with self._lock:
            if table not in self._tables:
                self._conn.execute(f"CREATE TABLE IF NOT EXISTS {table} (_id TEXT PRIMARY KEY, doc TEXT NOT NULL)")
                self._tables.add(table)
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                result = fn(self._conn, *args)
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            self._conn.execute("COMMIT")
            return result

    def close(self):
        with self._lock:
            self._conn.close()
