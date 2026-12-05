"""Single-writer local registry. Immutable bytes stay in the content store."""

import sqlite3
from contextlib import contextmanager
from threading import RLock

from .storage import LocalStorage, canonical, key


class Registry(LocalStorage):
    def __init__(self, root):
        super().__init__(root)
        self.guard = RLock()
        self.connection = sqlite3.connect(self.root / "registry.sqlite3", isolation_level=None, check_same_thread=False)
        self.connection.execute("CREATE TABLE IF NOT EXISTS records (collection TEXT, id TEXT, data BLOB NOT NULL, PRIMARY KEY(collection,id))")
        self.jobs_dir = self.root / "temporary"
        self.jobs_dir.mkdir(mode=0o700, exist_ok=True)

    @staticmethod
    def separate_profile(collection, name):
        return collection == "profiles" and name.startswith("voice.")

    @contextmanager
    def transaction(self):
        with self.guard:
            if self.connection.in_transaction:
                yield
                return
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                yield
                self.connection.commit()
            except BaseException:
                self.connection.rollback()
                raise

    def close(self):
        self.connection.close()

    def put(self, collection, name, value, *, replace=False):
        self.put_bytes(collection, name, canonical(value), replace=replace)

    def put_bytes(self, collection, name, value, *, replace=False):
        key(collection)
        key(name)
        if self.separate_profile(collection, name):
            return self._write(self.root / "restricted-profiles" / (name + ".json"), value, replace)
        with self.guard:
            try:
                statement = "INSERT OR REPLACE" if replace else "INSERT"
                self.connection.execute(statement + " INTO records VALUES (?,?,?)", (collection, name, value))
            except sqlite3.IntegrityError as error:
                raise FileExistsError(name) from error

    def raw(self, collection, name):
        key(collection)
        key(name)
        if self.separate_profile(collection, name):
            return (self.root / "restricted-profiles" / (name + ".json")).read_bytes()
        with self.guard:
            row = self.connection.execute("SELECT data FROM records WHERE collection=? AND id=?", (collection, name)).fetchone()
        if row is None:
            raise FileNotFoundError(name)
        return row[0]

    def get(self, collection, name):
        import json
        return json.loads(self.raw(collection, name))

    def list(self, collection):
        import json
        with self.guard:
            rows = self.connection.execute("SELECT data FROM records WHERE collection=? ORDER BY rowid", (key(collection),)).fetchall()
        values = [json.loads(row[0]) for row in rows]
        return values + (super().list("restricted-profiles") if collection == "profiles" else [])
