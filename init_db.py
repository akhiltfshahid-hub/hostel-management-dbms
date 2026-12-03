#!/usr/bin/env python3
"""Create hostel.db from schema.sql and seed it from seed.sql.

Usage:
    python init_db.py                 # creates ./hostel.db (skips if initialized)
    python init_db.py path/to/db.sqlite
    python init_db.py --clean         # delete and rebuild from scratch
"""
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
SCHEMA_SQL = HERE / "schema.sql"
SEED_SQL = HERE / "seed.sql"
TABLES = ("Hostel_Blocks", "Rooms", "Students", "Wardens",
          "Fee_Payments", "Complaints", "Users")


def init_db(db_path=None, clean=False):
    db_path = Path(db_path) if db_path else HERE / "hostel.db"
    if clean and db_path.exists():
        db_path.unlink()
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
            for t in TABLES
        ]
        over_capacity = conn.execute(
            "SELECT COUNT(*) FROM Rooms WHERE occupied_count > capacity"
        ).fetchone()[0]
        occupancy_mismatch = conn.execute(
            "SELECT COUNT(*) FROM Rooms r WHERE r.occupied_count <> "
            "(SELECT COUNT(*) FROM Students s WHERE s.room_id = r.room_id)"
        ).fetchone()[0]
        fk_violations = len(conn.execute("PRAGMA foreign_key_check").fetchall())
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]

        print(f"Created and populated: {db_path}")
        for name, count in counts:
            print(f"  {name:<15} {count}")
        print(f"  Blocks: {[r[0] for r in conn.execute('SELECT block_name FROM Hostel_Blocks ORDER BY block_id')]}")
        print(f"  Rooms over capacity: {over_capacity}")
        print(f"  Occupancy mismatches: {occupancy_mismatch}")
        print(f"  FK violations: {fk_violations}  |  integrity: {integrity}")
        print("room_vacancy_view:")
        for row in conn.execute("SELECT * FROM room_vacancy_view"):
            print("   ", row)
        print("Demo logins: 25SUUBECS1282 / student123  |  SNPSU@WARDEN01 / warden123")
        return db_path
    finally:
        conn.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    clean = "--clean" in args
    db_arg = next((a for a in args if not a.startswith("--")), None)
    init_db(db_arg, clean=clean)
