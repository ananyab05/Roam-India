"""A test-only relational fixture. Production is MySQL, not SQLite.

Use the real seed INSERT statements with equivalent SQLite tables to exercise
foreign keys, idempotence and parameterized reads without a running MySQL server.
The actual MySQL 8 import was separately verified by the project owner.
"""

import sqlite3, tempfile
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
DDL = """
CREATE TABLE states(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, kind TEXT NOT NULL);
CREATE TABLE destinations(id INTEGER PRIMARY KEY,state_id INTEGER NOT NULL REFERENCES states(id),
name TEXT NOT NULL,type TEXT,latitude REAL,longitude REAL,UNIQUE(state_id,name));
CREATE TABLE attractions(id INTEGER PRIMARY KEY,destination_id INTEGER NOT NULL REFERENCES destinations(id),
name TEXT NOT NULL,category TEXT,entry_fee REAL,visit_time REAL,UNIQUE(destination_id,name));
CREATE TABLE attraction_map_points(attraction_id INTEGER PRIMARY KEY REFERENCES attractions(id),latitude REAL NOT NULL,longitude REAL NOT NULL,source_url TEXT NOT NULL);
CREATE TABLE routes(id INTEGER PRIMARY KEY,source_id INTEGER NOT NULL REFERENCES destinations(id),
destination_id INTEGER NOT NULL REFERENCES destinations(id),transport TEXT,cost REAL,time REAL,distance REAL,
UNIQUE(source_id,destination_id,transport));
CREATE TABLE hotels(id INTEGER PRIMARY KEY,destination_id INTEGER NOT NULL REFERENCES destinations(id),
name TEXT,category TEXT,price_per_night REAL,UNIQUE(destination_id,name));
CREATE TABLE destination_transport(destination_id INTEGER PRIMARY KEY REFERENCES destinations(id),
road_region TEXT,rail_access BOOLEAN,airport_access BOOLEAN);
"""


def seed_statements(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    return (
        text.split("START TRANSACTION;", 1)[1]
        .split("COMMIT;", 1)[0]
        .replace("INSERT IGNORE", "INSERT OR IGNORE")
    )


@contextmanager
def catalogue():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "seed.sqlite"
        db = sqlite3.connect(path)
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(DDL)
        for _ in range(2):
            db.executescript(seed_statements("setup_mysql.sql"))
            db.executescript(seed_statements("update_catalogue.sql"))
            db.executescript(seed_statements("enrich_coordinates.sql"))
        db.close()
        yield path


class Cursor:
    def __init__(self, conn):
        self.cur = conn.cursor()

    def execute(self, sql, params):
        self.cur.execute(sql.replace("%s", "?"), params)

    def fetchall(self):
        return [dict(r) for r in self.cur.fetchall()]

    def close(self):
        self.cur.close()


class Connection:
    def __init__(self, path, **kwargs):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row

    def cursor(self, dictionary):
        if not dictionary:
            raise AssertionError("Expected dictionary rows.")
        return Cursor(self.conn)

    def close(self):
        self.conn.close()
