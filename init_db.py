#!/usr/bin/env python3
"""Create hostel.db from schema.sql and seed it from seed.sql.

Usage:
    python init_db.py                 # creates ./hostel.db
    python init_db.py path/to/db.sqlite
"""
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
SCHEMA_SQL = HERE / "schema.sql"
SEED_SQL = HERE / "seed.sql"


def init_db(db_path=None):
    db_path = Path(db_path) if db_path else HERE / "hostel.db"
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        already = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master "
            "WHERE type='table' AND name='Students'"
        ).fetchone()[0]
        if already:
            n = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
            print(f"{db_path}: already initialized ({n} students), skipping.")
            return db_path

        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
        conn.executescript(SEED_SQL.read_text(encoding="utf-8"))
        conn.commit()

        counts = [
            (t, conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
            for t in ("Hostel_Blocks", "Rooms", "Students",
                      "Wardens", "Fee_Payments", "Complaints")
        ]
        over_capacity = conn.execute(
            "SELECT COUNT(*) FROM Rooms WHERE occupied_count > capacity"
        ).fetchone()[0]
        print(f"Created and populated: {db_path}")
        for name, count in counts:
            print(f"  {name:<15} {count}")
        print(f"  Rooms over capacity: {over_capacity}")
        print("\nroom_vacancy_view:")
        for row in conn.execute("SELECT * FROM room_vacancy_view"):
            print("   ", row)
        return db_path
    finally:
        conn.close()


if __name__ == "__main__":
    init_db(sys.argv[1] if len(sys.argv) > 1 else None)
