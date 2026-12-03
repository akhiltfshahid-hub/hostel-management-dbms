# Hostel Management System — DBMS Lab Mini-Project

## 1. Project Overview & Tech Stack

- **Database:** SQLite — the file `hostel.db`
- **Schema:** `schema.sql` — 7 tables, 2 triggers, 1 view
- **Seed data:** `seed.sql` — 3 blocks (Block A/B/C), 8 rooms, 16 students, 3 wardens, 19 fee payments, 7 complaints, 2 auth users
- **Database builder:** `init_db.py` — `python init_db.py --clean` rebuilds `hostel.db` from `schema.sql` + `seed.sql` and prints counts, integrity and the vacancy view
- **Web app:** `app.py` — Python + Streamlit; run with `streamlit run app.py` (open http://localhost:8501)
- **Login:** Student `25SUUBECS1282` / `student123` · Warden `SNPSU@WARDEN01` / `warden123` (SHA-256 hashes; register new accounts in the app)
- **Dependencies:** `requirements.txt` (`streamlit>=1.50`, `pandas`, `plotly>=5.18`, `qrcode[pil]`)
- **Self-healing:** if `hostel.db` is missing, `app.py` rebuilds it from `schema.sql` + `seed.sql` on first launch

## 2. ER Diagram (Mermaid — entities, attributes, keys, cardinalities)

```mermaid
erDiagram
    Hostel_Blocks {
        INTEGER block_id PK
        TEXT block_name UNIQUE
        TEXT gender_type
    }
    Rooms {
        INTEGER room_id PK
        TEXT room_no UNIQUE
        INTEGER block_id FK
        INTEGER capacity
        INTEGER occupied_count
        TEXT room_type
        REAL monthly_rent
    }
    Students {
        TEXT usn PK
        TEXT name
        TEXT phone
        TEXT branch
        INTEGER year
        INTEGER room_id FK
        DATE join_date
    }
    Wardens {
        INTEGER warden_id PK
        TEXT name
        TEXT phone
        INTEGER block_id FK
    }
    Fee_Payments {
        INTEGER payment_id PK
        TEXT usn FK
        REAL amount
        TEXT month
        TEXT status
        DATE paid_date
    }
    Complaints {
        INTEGER complaint_id PK
        TEXT usn FK
        TEXT category
        TEXT description
        TEXT status
        DATETIME created_at
        TEXT warden_remarks
    }
    Users {
        INTEGER user_id PK
        TEXT login_id UNIQUE
        TEXT full_name
        TEXT password_hash
        TEXT role
        TEXT linked_usn FK
        INTEGER block_id FK
    }

    Hostel_Blocks ||--o{ Rooms : owns
    Hostel_Blocks ||--o{ Wardens : warden-of
    Rooms ||--o{ Students : has
    Students ||--o{ Fee_Payments : pays
    Students ||--o{ Complaints : files
    Students ||--o{ Users : student-login
    Hostel_Blocks ||--o{ Users : warden-login
```

Cardinalities: a `Hostel_Blocks` row owns 0..* `Rooms` and 0..* `Wardens`; a `Rooms` row hosts 0..* `Students` (each Student has at most one Room via `room_id`); a `Students` row pays 0..* `Fee_Payments` and files 0..* `Complaints`.

## 3. Relational Schema — Constraints

### Hostel_Blocks
- `block_id` INTEGER PRIMARY KEY
- `block_name` TEXT NOT NULL UNIQUE
- `gender_type` TEXT NOT NULL CHECK (`gender_type IN ('Male', 'Female', 'Other')`)

### Rooms
- `room_id` INTEGER PRIMARY KEY
- `room_no` TEXT NOT NULL UNIQUE
- `block_id` INTEGER NOT NULL REFERENCES Hostel_Blocks(block_id) ON DELETE CASCADE
- `capacity` INTEGER NOT NULL CHECK (`capacity >= 1`)
- `occupied_count` INTEGER NOT NULL DEFAULT 0 CHECK (`occupied_count >= 0 AND occupied_count <= capacity`)
- `room_type` TEXT NOT NULL CHECK (`room_type IN ('Single', 'Double', 'Triple', 'Quad')`)
- `monthly_rent` REAL NOT NULL CHECK (`monthly_rent > 0`)

### Students
- `usn` TEXT PRIMARY KEY
- `name` TEXT NOT NULL
- `phone` TEXT NOT NULL CHECK (`length(phone) BETWEEN 10 AND 13`)
- `branch` TEXT NOT NULL CHECK (`branch IN ('CSE', 'ISE', 'ECE', 'EEE', 'MECH', 'CIVIL')`)
- `year` INTEGER NOT NULL CHECK (`year BETWEEN 1 AND 4`)
- `room_id` INTEGER REFERENCES Rooms(room_id) ON DELETE CASCADE
- `join_date` DATE NOT NULL

### Wardens
- `warden_id` INTEGER PRIMARY KEY
- `name` TEXT NOT NULL
- `phone` TEXT NOT NULL CHECK (`length(phone) BETWEEN 10 AND 13`)
- `block_id` INTEGER NOT NULL REFERENCES Hostel_Blocks(block_id) ON DELETE CASCADE

### Fee_Payments
- `payment_id` INTEGER PRIMARY KEY
- `usn` TEXT NOT NULL REFERENCES Students(usn) ON DELETE CASCADE
- `amount` REAL NOT NULL CHECK (`amount > 0`)
- `month` TEXT NOT NULL CHECK (`month GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'`)
- `status` TEXT NOT NULL CHECK (`status IN ('Paid', 'Pending')`)
- `paid_date` DATE CHECK (`(status = 'Paid' AND paid_date IS NOT NULL) OR (status = 'Pending' AND paid_date IS NULL)`)

### Complaints
- `complaint_id` INTEGER PRIMARY KEY
- `usn` TEXT NOT NULL REFERENCES Students(usn) ON DELETE CASCADE
- `category` TEXT NOT NULL CHECK (`category IN ('Maintenance', 'Plumbing', 'Electrical', 'Noise', 'Cleanliness', 'Water Supply')`)
- `description` TEXT NOT NULL CHECK (`length(description) > 0`)
- `status` TEXT NOT NULL CHECK (`status IN ('Open', 'InProgress', 'Resolved')`)
- `created_at` DATETIME NOT NULL DEFAULT (`datetime('now')`)

## 4. Normalization Proof (1NF → 2NF → 3NF)

### Hostel_Blocks
- **1NF:** every attribute (`block_name`, `gender_type`) is atomic.
- **2NF:** PK is `block_id`; all non-key attributes are fully functionally dependent on it (single-column PK — no partial dependency possible).
- **3NF:** all non-key attributes depend only on `block_id`. `block_name` carries no dependency on other non-key attributes; the `UNIQUE` on it is an extra integrity constraint.

### Rooms
- **1NF:** `capacity`, `occupied_count`, `room_type`, `monthly_rent` are atomic.
- **2NF/3NF:** PK is `room_id`; `block_id`, `room_no`, `capacity`, `occupied_count`, `room_type`, `monthly_rent` all depend only on `room_id`. `occupied_count` is a deliberate maintained counter (see §5) — a controlled denormalization; the CHECK keeps it bounded, so data integrity is preserved.

### Students
- **1NF:** `name`, `phone`, `branch`, `year`, `join_date` atomic.
- **2NF/3NF:** PK is `usn`; every other attribute depends on `usn` alone. Storing `room_id` (a FK to `Rooms`) instead of copying `room_no`/`block_name`/rent removes the classic transitive dependency (`usn → room_id → Rooms.room_no`), so Students is in 3NF.

### Wardens
- PK is `warden_id`; `name`, `phone`, `block_id` depend only on it → 3NF.

### Fee_Payments
- PK is `payment_id`; `amount`, `month`, `status`, `paid_date` are attributes of the payment event; `usn` is the FK. No stored attribute is a copy of Student data — student info comes only through joins → 3NF.

### Complaints
- PK is `complaint_id`; `usn`, `category`, `description`, `status`, `created_at` depend only on it → 3NF.

## 5. Triggers & View (`schema.sql`)

### `students_after_insert`
```sql
CREATE TRIGGER IF NOT EXISTS students_after_insert
AFTER INSERT ON Students
WHEN NEW.room_id IS NOT NULL
BEGIN
    UPDATE Rooms
       SET occupied_count = occupied_count + 1
     WHERE room_id = NEW.room_id;
END;
```

### `students_after_delete`
```sql
CREATE TRIGGER IF NOT EXISTS students_after_delete
AFTER DELETE ON Students
WHEN OLD.room_id IS NOT NULL
BEGIN
    UPDATE Rooms
       SET occupied_count = occupied_count - 1
     WHERE room_id = OLD.room_id;
END;
```
- Inserting a Student increments the room's `occupied_count`; deleting one decrements it (verified live: Room 103 went 1 → 2 on insert, back to 1 on delete).
- Over-allocation is caught by the `Rooms.occupied_count <= capacity` CHECK — the trigger's UPDATE raises it, so the student insert fails.
- There is deliberately no UPDATE trigger (only the two above were requested); changing `room_id` via UPDATE would need one added.

### View `room_vacancy_view`
```sql
CREATE VIEW IF NOT EXISTS room_vacancy_view AS
SELECT r.room_no, b.block_name, r.capacity, r.occupied_count,
       r.capacity - r.occupied_count AS available_beds
FROM Rooms r
JOIN Hostel_Blocks b ON b.block_id = r.block_id
ORDER BY b.block_name, r.room_no;
```
Virtual (not stored), always reflects live `occupied_count`; used by the Dashboard KPI and Room Allocation (`available_beds > 0`).

## 6. 10 DBMS Viva Questions (answers tailored to this Hostel Management System)

1. **Why is `PRAGMA foreign_keys = ON` executed on every connection in app.py?**
   SQLite does not enforce FKs by default — it's off unless set per connection. `get_conn()` opens a new connection for every query, so it sets the pragma each time. With it on, FK constraints are checked and `ON DELETE CASCADE` works.
2. **What does ON DELETE CASCADE do here?**
   When a parent row is deleted, dependent rows are deleted automatically. Examples: deleting a `Hostel_Blocks` row deletes its Rooms and Wardens; deleting a Room deletes Students in it; deleting a Student deletes their Fee_Payments and Complaints.
3. **What is the CHECK on `Rooms.occupied_count` for?**
   `CHECK (occupied_count >= 0 AND occupied_count <= capacity)` keeps the counter consistent with capacity. The insert trigger relies on it: admitting a student into a full room makes the trigger's UPDATE violate the CHECK, so the insert fails with an error.
4. **How is "rooms with available beds" enforced?**
   Two layers: the UI lists only rooms from `room_vacancy_view WHERE available_beds > 0`; and at DB level the trigger increments `occupied_count` and the CHECK rejects over-capacity inserts — allocation without a free bed is impossible.
5. **Explain the two triggers.**
   `students_after_insert`: `AFTER INSERT ON Students WHEN NEW.room_id IS NOT NULL` → `UPDATE Rooms SET occupied_count = occupied_count + 1 WHERE room_id = NEW.room_id`. `students_after_delete`: `AFTER DELETE ON Students WHEN OLD.room_id IS NOT NULL` → `UPDATE Rooms SET occupied_count = occupied_count - 1 WHERE room_id = OLD.room_id`.
6. **Table vs view: what's the difference?**
   A view is virtual/derived — not stored as rows, computed from base tables at query time, so `room_vacancy_view` always shows live vacancy. Tables store the data (Blocks, Rooms, Students, …).
7. **Why is `usn` a TEXT PRIMARY KEY instead of an auto-increment integer?**
   USN is the natural unique key of a Student — defined as unique, so it serves as the PK; `INTEGER PRIMARY KEY` is just the SQLite rowid alias and isn't needed here. FKs from `Fee_Payments` and `Complaints` reference this natural key.
8. **Why store `room_id` in Students instead of `room_no`/block name?**
   Normalization: copying `room_no`/`block_name` would create a transitive dependency path `usn → room_id → Rooms.room_no` and denormalized updates on room changes. Storing the FK keeps every Student attribute functionally dependent only on `usn` (3NF).
9. **What happens if you delete a Room that still has Students?**
   With FK on + CASCADE, the Students are deleted. Then `students_after_delete` fires per student with `UPDATE Rooms SET occupied_count = occupied_count - 1 WHERE room_id = OLD.room_id` — the room row is already gone, so 0 rows are updated; no error occurs.
10. **Why is `occupied_count` denormalized despite 3NF?**
    Strict 3NF wants all non-key attributes non-transitively dependent on the PK; `occupied_count` is derived from Students. It's a deliberate denormalization for performance — "available beds" is a hot read (Dashboard KPI, Room Allocation). Triggers keep it consistent and the CHECK bounds it, making it a usable DBMS-lab design.

## 7. Reproduction & Files

```
python init_db.py          # creates + seeds hostel.db (prints counts + vacancy view)
python -m py_compile app.py
streamlit run app.py       # then open http://localhost:8501
```

Files: `schema.sql`, `seed.sql`, `init_db.py`, `app.py`, `requirements.txt`, `hostel.db`
