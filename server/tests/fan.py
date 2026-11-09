"""Tests look into the Server's database: since phase 7 10D every factory has its own. FanDB reads a run's
collections in every factory database at once (the tests do not need to know which factory holds a run)."""

from __future__ import annotations

from typing import Any

FACTORY = {"runs", "jobs", "packets", "join_buffers", "gate_held", "gate_timers", "gate_seen",
           "series_locks", "series_done", "receipts", "box_counters", "flow_versions"}


def drop_all(client, name: str) -> None:
    """The central database and every factory database of it."""
    for n in client.list_database_names():
        if n == name or n.startswith(name + "_f_"):
            client.drop_database(n)


class _Cursor:
    def __init__(self, parts):
        self._parts, self._sort, self._limit = parts, None, None

    def sort(self, key, direction=1):
        self._sort = [(key, direction)] if isinstance(key, str) else list(key)
        return self

    def limit(self, n):
        self._limit = n
        return self

    def __iter__(self):
        docs = [d for c in self._parts for d in c]
        for k, d in reversed(self._sort or []):
            docs.sort(key=lambda x: (x.get(k) is None, x.get(k)), reverse=d < 0)
        return iter(docs[: self._limit] if self._limit else docs)


class _Fan:
    def __init__(self, colls):
        self._colls = colls

    def find(self, *a, **k):
        return _Cursor([c.find(*a, **k) for c in self._colls])

    def find_one(self, *a, **k):
        for c in self._colls:
            d = c.find_one(*a, **k)
            if d is not None:
                return d
        return None

    def count_documents(self, *a, **k):
        return sum(c.count_documents(*a, **k) for c in self._colls)

    def update_one(self, flt, *a, **k):
        for c in self._colls:
            r = c.update_one(flt, *a, **k)
            if r.matched_count:
                return r
        return r

    def aggregate(self, *a, **k):
        return [d for c in self._colls for d in c.aggregate(*a, **k)]


class FanDB:
    def __init__(self, central):
        self.central = central
        self.client = central.client
        self.name = central.name

    def factory(self, flow: str):
        """The real database of one factory (None = it has none yet)."""
        reg = self.central["factory_dbs"].find_one({"name": flow})
        return self.client[f"{self.name}_f_{reg['_id']}"] if reg else None

    def __getitem__(self, name: str) -> Any:
        if name not in FACTORY:
            return self.central[name]
        keys = [r["_id"] for r in self.central["factory_dbs"].find({}, {"_id": 1})]
        return _Fan([self.client[f"{self.name}_f_{k}"][name] for k in keys])

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]
