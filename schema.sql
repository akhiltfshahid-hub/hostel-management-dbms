-- hostel.db schema — Hostel Management System (3NF, SQLite)
-- Apply: sqlite3 hostel.db < schema.sql
-- Or via Python helper: python init_db.py  (runs schema.sql, then seed.sql)

PRAGMA foreign_keys = ON;

-- ============================================================== Hostel_Blocks
CREATE TABLE Hostel_Blocks (
    block_id    INTEGER PRIMARY KEY,
    block_name  TEXT NOT NULL UNIQUE,
    gender_type TEXT NOT NULL
                CHECK (gender_type IN ('Male', 'Female', 'Other'))
);

-- ============================================================== Rooms
CREATE TABLE Rooms (
    room_id        INTEGER PRIMARY KEY,
    room_no        TEXT NOT NULL UNIQUE,
    block_id       INTEGER NOT NULL
                    REFERENCES Hostel_Blocks(block_id) ON DELETE CASCADE,
    capacity       INTEGER NOT NULL CHECK (capacity >= 1),
    occupied_count INTEGER NOT NULL DEFAULT 0
                    CHECK (occupied_count >= 0 AND occupied_count <= capacity),
    room_type      TEXT NOT NULL
                    CHECK (room_type IN ('Single', 'Double', 'Triple', 'Quad')),
    monthly_rent   REAL NOT NULL CHECK (monthly_rent > 0)
);

-- ============================================================== Students
CREATE TABLE Students (
    usn       TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    phone     TEXT NOT NULL CHECK (length(phone) BETWEEN 10 AND 13),
    branch    TEXT NOT NULL
              CHECK (branch IN ('CSE', 'ISE', 'ECE', 'EEE', 'MECH', 'CIVIL')),
    year      INTEGER NOT NULL CHECK (year BETWEEN 1 AND 4),
    room_id   INTEGER REFERENCES Rooms(room_id) ON DELETE CASCADE,
    join_date DATE NOT NULL
);

-- ============================================================== Wardens
CREATE TABLE Wardens (
    warden_id INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    phone     TEXT NOT NULL CHECK (length(phone) BETWEEN 10 AND 13),
    block_id  INTEGER NOT NULL
                       REFERENCES Hostel_Blocks(block_id) ON DELETE CASCADE
);

-- ============================================================== Fee_Payments
CREATE TABLE Fee_Payments (
    payment_id INTEGER PRIMARY KEY,
    usn        TEXT NOT NULL
                       REFERENCES Students(usn) ON DELETE CASCADE,
    amount     REAL NOT NULL CHECK (amount > 0),
    month      TEXT NOT NULL
                       CHECK (month GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'),
    status     TEXT NOT NULL CHECK (status IN ('Paid', 'Pending')),
    paid_date  DATE
                       CHECK ((status = 'Paid'    AND paid_date IS NOT NULL)
                           OR (status = 'Pending' AND paid_date IS NULL))
);

-- ============================================================== Complaints
CREATE TABLE Complaints (
    complaint_id INTEGER PRIMARY KEY,
    usn          TEXT NOT NULL
                         REFERENCES Students(usn) ON DELETE CASCADE,
    category     TEXT NOT NULL
                         CHECK (category IN ('Maintenance', 'Plumbing', 'Electrical',
                                             'Noise', 'Cleanliness', 'Water Supply')),
    description  TEXT NOT NULL CHECK (length(description) > 0),
    status       TEXT NOT NULL CHECK (status IN ('Open', 'InProgress', 'Resolved')),
    created_at   DATETIME NOT NULL DEFAULT (datetime('now')),
    warden_remarks TEXT NULL
);

-- ============================================================== Users (auth)
CREATE TABLE Users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    login_id      TEXT UNIQUE NOT NULL,
    full_name     TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('Student', 'Warden')),
    linked_usn    TEXT NULL REFERENCES Students(usn) ON DELETE CASCADE,
    block_id      INTEGER NULL REFERENCES Hostel_Blocks(block_id) ON DELETE CASCADE
);

-- ============================================================== Triggers
CREATE TRIGGER IF NOT EXISTS students_after_insert
AFTER INSERT ON Students
WHEN NEW.room_id IS NOT NULL
BEGIN
    UPDATE Rooms
       SET occupied_count = occupied_count + 1
     WHERE room_id = NEW.room_id;
END;

CREATE TRIGGER IF NOT EXISTS students_after_delete
AFTER DELETE ON Students
WHEN OLD.room_id IS NOT NULL
BEGIN
    UPDATE Rooms
       SET occupied_count = occupied_count - 1
     WHERE room_id = OLD.room_id;
END;

-- ============================================================== View
CREATE VIEW IF NOT EXISTS room_vacancy_view AS
SELECT
    r.room_no,
    b.block_name,
    r.capacity                    AS capacity,
    r.occupied_count              AS occupied_beds,
    r.capacity - r.occupied_count AS available_beds
FROM Rooms r
JOIN Hostel_Blocks b ON b.block_id = r.block_id
ORDER BY b.block_name, r.room_no;
