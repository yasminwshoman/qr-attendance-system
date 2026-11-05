PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY,
 full_name TEXT NOT NULL CHECK(length(full_name) BETWEEN 2 AND 100),
 email TEXT NOT NULL COLLATE NOCASE UNIQUE,
 student_number TEXT UNIQUE,
 password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('student','instructor','admin')),
 created_at INTEGER NOT NULL,
 CHECK(role != 'student' OR length(student_number) > 0)
);
CREATE TABLE IF NOT EXISTS courses (
 id INTEGER PRIMARY KEY,
 course_code TEXT NOT NULL COLLATE NOCASE,
 name TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '',
 semester TEXT NOT NULL,
 created_at INTEGER NOT NULL,
 UNIQUE(course_code, semester)
);
CREATE TABLE IF NOT EXISTS course_instructors (
 id INTEGER PRIMARY KEY,
 course_id INTEGER NOT NULL REFERENCES courses(id),
 instructor_id INTEGER NOT NULL REFERENCES users(id),
 UNIQUE(course_id,instructor_id)
);
CREATE TABLE IF NOT EXISTS enrollments (
 id INTEGER PRIMARY KEY,
 course_id INTEGER NOT NULL REFERENCES courses(id),
 student_id INTEGER NOT NULL REFERENCES users(id),
 enrolled_at INTEGER NOT NULL,
 UNIQUE(course_id,student_id)
);
CREATE TABLE IF NOT EXISTS attendance_sessions (
 id INTEGER PRIMARY KEY,
 course_id INTEGER NOT NULL REFERENCES courses(id),
 instructor_id INTEGER NOT NULL REFERENCES users(id),
 started_at INTEGER NOT NULL,
 deadline_at INTEGER NOT NULL CHECK(deadline_at = started_at + 600000000),
 closed_at INTEGER,
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
 nonce TEXT NOT NULL,
 CHECK((status='active' AND closed_at IS NULL) OR (status='closed' AND closed_at IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_session ON attendance_sessions(course_id) WHERE status='active';
CREATE TABLE IF NOT EXISTS attendance_records (
 id INTEGER PRIMARY KEY,
 session_id INTEGER NOT NULL REFERENCES attendance_sessions(id),
 student_id INTEGER NOT NULL REFERENCES users(id),
 status TEXT NOT NULL CHECK(status IN ('present','absent')),
 marked_at INTEGER NOT NULL,
 marking_method TEXT NOT NULL CHECK(marking_method IN ('qr','manual')),
 UNIQUE(session_id,student_id)
);
CREATE TABLE IF NOT EXISTS attendance_corrections (
 id INTEGER PRIMARY KEY,
 attendance_record_id INTEGER NOT NULL REFERENCES attendance_records(id),
 instructor_id INTEGER NOT NULL REFERENCES users(id),
 previous_status TEXT NOT NULL CHECK(previous_status IN ('present','absent')),
 new_status TEXT NOT NULL CHECK(new_status IN ('present','absent')),
 reason TEXT NOT NULL CHECK(length(trim(reason)) BETWEEN 3 AND 500),
 corrected_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS enrollment_student ON enrollments(student_id);
CREATE INDEX IF NOT EXISTS sessions_course_time ON attendance_sessions(course_id,started_at);
CREATE INDEX IF NOT EXISTS records_student ON attendance_records(student_id,session_id);
CREATE TRIGGER IF NOT EXISTS corrections_no_update BEFORE UPDATE ON attendance_corrections
 BEGIN SELECT RAISE(ABORT, 'Audit entries are immutable'); END;
CREATE TRIGGER IF NOT EXISTS corrections_no_delete BEFORE DELETE ON attendance_corrections
 BEGIN SELECT RAISE(ABORT, 'Audit entries are immutable'); END;
