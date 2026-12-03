-- hostel.db seed data. Run AFTER schema.sql (or via: python init_db.py).
-- occupied_count is intentionally omitted — the Students triggers fill it in.

-- Hostel_Blocks (block_id, block_name, gender_type)
INSERT INTO Hostel_Blocks (block_id, block_name, gender_type) VALUES
    (1, 'Block A', 'Male'),
    (2, 'Block B', 'Female'),
    (3, 'Block C',  'Male');

-- Rooms (room_id, room_no, block_id, capacity, room_type, monthly_rent)
INSERT INTO Rooms (room_id, room_no, block_id, capacity, room_type, monthly_rent) VALUES
    (101, '101', 1, 4, 'Quad',   8000.00),
    (102, '102', 1, 4, 'Quad',   8000.00),
    (103, '103', 1, 2, 'Double', 5500.00),
    (201, '201', 2, 4, 'Quad',   7500.00),
    (202, '202', 2, 4, 'Quad',   7500.00),
    (203, '203', 2, 4, 'Double', 6000.00),
    (301, '301', 3, 2, 'Double', 6500.00),
    (302, '302', 3, 2, 'Double', 6500.00);

-- Wardens (warden_id, name, phone, block_id)
INSERT INTO Wardens (warden_id, name, phone, block_id) VALUES
    (1, 'Rajesh Kumar', '9123456781', 1),
    (2, 'Priya Desai',  '9223456782', 2),
    (3, 'Amit Patel',   '9323456783', 3);

-- Students (usn, name, phone, branch, year, room_id, join_date)
INSERT INTO Students (usn, name, phone, branch, year, room_id, join_date) VALUES
    ('22CSE001', 'Arjun Sharma',   '9876540001', 'CSE',   2, 101, '2022-06-15'),
    ('22ISE002', 'Sneha Iyer',     '9876540002', 'ISE',   3, 101, '2022-07-10'),
    ('22ECE003', 'Rahul Menon',    '9876540003', 'ECE',   2, 101, '2022-08-20'),
    ('22EEE004', 'Priya Nair',     '9876540004', 'EEE',   4, 102, '2022-06-30'),
    ('22MECH005', 'Karthik Rao',   '9876540005', 'MECH',  2, 102, '2022-09-05'),
    ('22CIVIL006', 'Divya Shankar', '9876540006', 'CIVIL', 3, 103, '2022-10-01'),
    ('21ISE007', 'Rohan Patel',    '9876540007', 'ISE',   1, 201, '2023-01-12'),
    ('22CSE008', 'Mala Singh',     '9876540008', 'CSE',   4, 201, '2022-11-20'),
    ('22ISE009', 'Vinay Krishnan', '9876540009', 'ISE',   2, 201, '2022-12-31'),
    ('22ECE010', 'Pooja D''Souza', '9876540010', 'ECE',   3, 202, '2022-02-14'),
    ('22MECH011', 'Rahul Bhat',    '9876540011', 'MECH',  4, 202, '2022-03-08'),
    ('21CIVIL012', 'Geetha Mathew', '9876540012', 'CIVIL', 2, 203, '2023-05-22'),
    ('22ISE013', 'Danish Khan',    '9876540013', 'ISE',   3, 301, '2022-04-18'),
    ('22ECE014', 'Sujata Hegde',   '9876540014', 'ECE',   4, 302, '2022-05-26'),
    ('22CSE015', 'Rajesh Lobo',    '9876540015', 'CSE',   2, 302, '2022-07-04'),
    ('25SUUBECS1282', 'Sayantan Roy', '9876540016', 'CSE', 2, 102, '2025-08-12');

-- Fee_Payments (payment_id, usn, amount, month, status, paid_date)
-- Months in YYYY-MM; Paid rows have paid_date, Pending rows have NULL.
INSERT INTO Fee_Payments (payment_id, usn, amount, month, status, paid_date) VALUES
    (1,  '22CSE001', 12000.00, '2026-07', 'Paid',    '2026-07-10'),
    (2,  '22CSE001',  8000.00, '2026-08', 'Paid',    '2026-08-05'),
    (3,  '22ISE002', 10000.00, '2026-07', 'Paid',    '2026-07-18'),
    (4,  '22ISE002',  8000.00, '2026-08', 'Pending', NULL),
    (5,  '22ECE003', 10000.00, '2026-07', 'Paid',    '2026-07-12'),
    (6,  '22ECE003',  9000.00, '2026-09', 'Paid',    '2026-09-03'),
    (7,  '22EEE004', 12000.00, '2026-07', 'Paid',    '2026-07-20'),
    (8,  '22MECH005', 8000.00, '2026-08', 'Pending', NULL),
    (9,  '22CIVIL006',10000.00, '2026-07', 'Paid',    '2026-07-25'),
    (10, '21ISE007',  9000.00, '2026-08', 'Paid',    '2026-08-10'),
    (11, '21ISE007',  8000.00, '2026-09', 'Pending', NULL),
    (12, '22CSE008', 12000.00, '2026-07', 'Paid',    '2026-07-08'),
    (13, '22CSE008',  8000.00, '2026-08', 'Paid',    '2026-08-12'),
    (14, '22ECE010', 10000.00, '2026-07', 'Pending', NULL),
    (15, '22MECH011', 8000.00, '2026-07', 'Paid',    '2026-07-14'),
    (16, '22MECH011', 9000.00, '2026-08', 'Pending', NULL),
    (17, '21ISE007', 10000.00, '2026-08', 'Paid',    '2026-08-01'),
    (18, '22ECE014',  8000.00, '2026-10', 'Paid',    '2026-10-05'),
    (19, '25SUUBECS1282', 8000.00, '2026-11', 'Pending', NULL);

-- Complaints (complaint_id, usn, category, description, status, created_at)
INSERT INTO Complaints (complaint_id, usn, category, description, status, created_at) VALUES
    (1, '22CSE001', 'Maintenance',   'Bathroom tiles in room 101 are cracked',     'Open',       '2026-11-01 10:30:00'),
    (2, '22ISE002', 'Plumbing',      'Noisy pipe at night in room 102',            'InProgress', '2026-11-02 08:15:00'),
    (3, '22ECE003', 'Noise',         'Roommate talks loudly late at night',       'Open',       '2026-11-01 22:40:00'),
    (4, '22MECH005','Electrical',    'Plug points not working near study area',    'Open',       '2026-11-03 15:10:00'),
    (5, '22ISE013','Cleanliness',    'Hallway dirty',                              'Resolved',   '2026-11-05 18:22:00'),
    (6, '22ECE010','Water Supply',   'Water supply low in the evening',            'Open',       '2026-11-04 09:30:00'),
    (7, '25SUUBECS1282', 'Maintenance', 'Ceiling fan in room 102 is wobbling',      'Open',       '2026-11-06 09:00:00');

-- Users (SHA-256 hashes: student123 / warden123)
INSERT INTO Users (user_id, login_id, full_name, password_hash, role, linked_usn, block_id) VALUES
    (1, '25SUUBECS1282', 'Sayantan Roy', '703b0a3d6ad75b649a28adde7d83c6251da457549263bc7ff45ec709b0a8448b', 'Student', '25SUUBECS1282', NULL),
    (2, 'SNPSU@WARDEN01', 'Rajesh Kumar', 'a08cacabcf3487a4830186ace52ea1cb2cabe3a69b9a037f2fcd67218963aaa3', 'Warden', NULL, 1);

