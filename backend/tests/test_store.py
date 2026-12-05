"""The SQLite document store that holds accounts, agents, keys and traces."""
import asyncio

import pytest

from store import Database, DuplicateKeyError


def run(coro):
    return asyncio.run(coro)


def test_insert_find_sort_limit_and_projection():
    async def go():
        db = Database()
        for i in range(5):
            await db.items.insert_one({"id": f"i{i}", "n": i, "owner": "a" if i % 2 else "b", "on": i < 3})
        newest = await db.items.find({}, {"_id": 0}).sort("n", -1).limit(2).to_list(10)
        assert [d["n"] for d in newest] == [4, 3] and "_id" not in newest[0]
        assert await db.items.count_documents({"owner": "a"}) == 2
        assert await db.items.count_documents({"on": True}) == 3
        picked = await db.items.find({"id": {"$in": ["i1", "i4"]}}, {"_id": 0, "n": 1}).to_list(10)
        assert sorted(d["n"] for d in picked) == [1, 4] and set(picked[0]) == {"n"}
        assert await db.items.find({"id": {"$in": []}}).to_list(10) == []
        assert await db.items.sum("n") == 10
        assert await db.empty.sum("n") == 0
    run(go())


def test_ids_and_lookup_by_id():
    async def go():
        db = Database()
        _id = (await db.people.insert_one({"email": "a@b.co"})).inserted_id
        assert isinstance(_id, str)
        assert (await db.people.find_one({"_id": _id}))["email"] == "a@b.co"
        assert await db.people.find_one({"_id": "nope"}) is None
    run(go())


def test_updates_upsert_and_find_one_and_update():
    async def go():
        db = Database()
        res = await db.users.update_one(
            {"user_id": "u1"}, {"$set": {"seen": 1}, "$setOnInsert": {"first": 1, "user_id": "u1"}, "$inc": {"chats": 1}},
            upsert=True)
        assert res.matched_count == 0
        res = await db.users.update_one(
            {"user_id": "u1"}, {"$set": {"seen": 2}, "$setOnInsert": {"first": 9}, "$inc": {"chats": 2}}, upsert=True)
        assert res.matched_count == 1
        doc = await db.users.find_one({"user_id": "u1"}, {"_id": 0})
        assert doc == {"user_id": "u1", "seen": 2, "first": 1, "chats": 3}
        assert await db.users.count_documents({}) == 1

        before = await db.users.find_one_and_update({"user_id": "u1"}, {"$inc": {"chats": 1}}, projection={"_id": 0})
        assert before["chats"] == 3
        assert (await db.users.find_one({"user_id": "u1"}))["chats"] == 4
        assert await db.users.find_one_and_update({"user_id": "zz"}, {"$inc": {"chats": 1}}) is None

        await db.users.insert_one({"user_id": "u2", "seen": 2})
        assert (await db.users.update_many({"seen": 2}, {"$set": {"seen": 0}})).matched_count == 2
        assert (await db.users.update_one({"user_id": "zz"}, {"$set": {"x": 1}})).matched_count == 0
    run(go())


def test_delete_one_and_many():
    async def go():
        db = Database()
        for i in range(4):
            await db.rows.insert_one({"k": "same", "i": i})
        assert (await db.rows.delete_one({"k": "same"})).deleted_count == 1
        assert (await db.rows.delete_many({"k": "same"})).deleted_count == 3
        assert (await db.rows.delete_one({"k": "same"})).deleted_count == 0
    run(go())


def test_unique_index_and_text_search():
    async def go():
        db = Database()
        await db.accounts.create_index("email", unique=True)
        await db.accounts.insert_one({"email": "a@b.co"})
        with pytest.raises(DuplicateKeyError):
            await db.accounts.insert_one({"email": "a@b.co"})
        assert await db.accounts.count_documents({}) == 1
        await db.accounts.insert_one({"email": "Zoe_%@b.co"})
        found = await db.accounts.find({"email": {"$contains": "zoe_%"}}).to_list(10)
        assert [d["email"] for d in found] == ["Zoe_%@b.co"]
        assert await db.accounts.find({"email": {"$contains": "x%"}}).to_list(10) == []
    run(go())


def test_rejects_unsafe_names_and_unknown_operators():
    async def go():
        db = Database()
        with pytest.raises(ValueError):
            await db.rows.find_one({"a'); DROP TABLE rows; --": 1})
        with pytest.raises(ValueError):
            await db.rows.find_one({"a": {"$gt": 1}})
        with pytest.raises(ValueError):
            await db.rows.update_one({"a": 1}, {"$push": {"b": 1}})
    run(go())


def test_data_survives_reopening_the_file(tmp_path):
    async def go():
        path = tmp_path / "remember.db"
        db = Database(path)
        await db.notes.insert_one({"text": "kept"})
        db.close()
        assert (await Database(path).notes.find_one({}))["text"] == "kept"
    run(go())
