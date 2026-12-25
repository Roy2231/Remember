"""Keeps each account's data apart.

A workspace is one account's private space: its agents, API keys, end users,
sessions, traces and memories. With sign-in switched on, every GitHub account
gets its own workspace. With sign-in off there is a single workspace, "local".

The workspace for the current request is set once, when the request is
authenticated (by a sign-in or by an API key). ``WorkspaceDatabase`` and
``WorkspaceStore`` then apply it to every read and write, so a route cannot
reach another account's data by forgetting a filter.
"""
from contextvars import ContextVar

__all__ = ["LOCAL", "use", "require_explicit", "current", "WorkspaceDatabase", "WorkspaceStore"]

LOCAL = "local"
FIELD = "workspace"
_UNSET = object()

_current = ContextVar("remember_workspace", default=LOCAL)


def use(workspace_id):
    """Make ``workspace_id`` the workspace for the rest of this request."""
    _current.set(str(workspace_id or LOCAL))


def require_explicit():
    """Refuse all data access until ``use`` is called. For requests that are not authenticated yet."""
    _current.set(_UNSET)


def current():
    value = _current.get()
    if value is _UNSET:
        raise RuntimeError("No workspace has been chosen for this request")
    return value


def _strip(doc):
    if isinstance(doc, dict):
        doc.pop(FIELD, None)
    return doc


class _Cursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def sort(self, *args, **kwargs):
        self._cursor.sort(*args, **kwargs)
        return self

    def limit(self, n):
        self._cursor.limit(n)
        return self

    async def to_list(self, length=None):
        return [_strip(d) for d in await self._cursor.to_list(length)]


class _Collection:
    """A collection narrowed to the current workspace."""

    def __init__(self, collection):
        self._c = collection

    @staticmethod
    def _q(query=None):
        return {**(query or {}), FIELD: current()}

    def find(self, query=None, projection=None):
        return _Cursor(self._c.find(self._q(query), projection))

    async def find_one(self, query=None, projection=None):
        return _strip(await self._c.find_one(self._q(query), projection))

    async def insert_one(self, doc):
        return await self._c.insert_one({**doc, FIELD: current()})

    async def update_one(self, query, update, upsert=False):
        if upsert:
            update = {**update, "$setOnInsert": {**update.get("$setOnInsert", {}), FIELD: current()}}
        return await self._c.update_one(self._q(query), update, upsert=upsert)

    async def update_many(self, query, update):
        return await self._c.update_many(self._q(query), update)

    async def find_one_and_update(self, query, update, projection=None):
        return _strip(await self._c.find_one_and_update(self._q(query), update, projection=projection))

    async def delete_one(self, query):
        return await self._c.delete_one(self._q(query))

    async def delete_many(self, query):
        return await self._c.delete_many(self._q(query))

    async def count_documents(self, query=None):
        return await self._c.count_documents(self._q(query))

    async def sum(self, field, query=None):
        return await self._c.sum(field, self._q(query))


class WorkspaceDatabase:
    """``Database`` whose collections only see the current workspace.

    ``get_database`` is called on every use, so the underlying database can be swapped (tests do).
    """

    def __init__(self, get_database):
        self._get = get_database

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return _Collection(self._get()[name])

    __getitem__ = __getattr__


async def adopt_unowned(database, collections):
    """Give documents written before workspaces existed to the local workspace."""
    for name in collections:
        await database[name].update_many({FIELD: None}, {"$set": {FIELD: LOCAL}})


_KEYED = ("hgetall", "hget", "hset", "hincrby", "delete", "smembers", "scard", "sadd", "srem")


def _key(key):
    # The local workspace keeps the original key names, so existing data files keep working.
    ws = current()
    return key if ws == LOCAL else f"ws:{ws}:{key}"


class _Pipeline:
    def __init__(self, pipeline):
        self._p = pipeline

    def execute(self):
        return self._p.execute()


class WorkspaceStore:
    """``MemoryStore`` whose keys are kept apart per workspace."""

    def __init__(self, store):
        self._s = store

    def pipeline(self):
        return _Pipeline(self._s.pipeline())

    def delete_everything(self):
        """Remove all of the current workspace's memories. Not offered for the local workspace."""
        ws = current()
        if ws == LOCAL:
            raise RuntimeError("The local workspace is not deleted this way")
        self._s.delete_prefix(f"ws:{ws}:")

    def close(self):
        self._s.close()


def _direct(name):
    def call(self, key, *args, **kwargs):
        return getattr(self._s, name)(_key(key), *args, **kwargs)
    call.__name__ = name
    return call


def _queued(name):
    def call(self, key, *args, **kwargs):
        getattr(self._p, name)(_key(key), *args, **kwargs)
        return self
    call.__name__ = name
    return call


for _name in _KEYED:
    setattr(WorkspaceStore, _name, _direct(_name))
    setattr(_Pipeline, _name, _queued(_name))
