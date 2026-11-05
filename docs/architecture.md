# Architecture and database design

`app.py` creates the Flask application, registers auth/admin/instructor/student/course Blueprints, installs CSRF and role loading, and registers CLI commands. `config.py` reads environment configuration. `database.py` owns sqlite3 connections, schema initialization, and explicit immediate transactions. `models.py` contains small dataclasses. `services/clock.py`, `qr_service.py`, `attendance_service.py`, and `reporting_service.py` implement business rules independently from HTTP.

`routes/` contains request validation and authorization; `templates/` reusable Jinja pages; `static/css`, `static/js`, `static/vendor` local assets; `tests/` temporary-database unittest cases; `docs/diagrams` Mermaid; `instance/` ignored runtime database and launcher secret.

| Resource | Student | Instructor | Admin |
|---|---|---|---|
| Dashboard, logout | Own | Own | Own |
| Courses and reports | Enrolled / own records | Assigned / course records | All |
| Start / display / close session | No | Assigned | All |
| Check in | Own identity, eligible enrollment | No | No |
| Correct records / audit | No | Assigned | All |
| Create course, assign instructor, enroll, manage users | No | No | Yes |

## Schema
Authoritative definitions are `schema.sql`. All tables have integer primary keys. Users have unique case-insensitive email and nullable unique student number, checked roles, and required numbers for students. Courses have unique (course_code, semester). Course instructors have unique (course_id, instructor_id), enrollments unique (course_id, student_id), and attendance records unique (session_id, student_id). Sessions have checked status and a 600-second deadline; a partial unique index allows one active row per course. Records check present/absent and qr/manual method. Corrections reference records and actor and store previous/new status, reason, timestamp; update/delete triggers protect the audit. Foreign keys restrict deletes to protect history. Indexes cover enrollment, course sessions, and record lookups.

## QR validation and concurrency
Tokens are opaque signed payloads, not attendance URLs. Signature comparison is constant time. Both signing and verification use the same injected clock. Verification checks payload shape, signature, session identity/nonce, interval, status, deadline and enrollment. BEGIN IMMEDIATE serializes check-in, close, correction and session-start writes. UNIQUE(session_id, student_id) remains the final duplicate safeguard. No student identifier is accepted from the browser for check-in. Session JSON and SVG responses are private/no-store.

## Test strategy
FakeClock advances without sleeping. Tests are written before the QR/time services. Assert boundaries at 0, 29, 30, 599, 600 seconds; future/wrong/tampered tokens; expired/closed sessions; duplicate and corrected records; enrollment timing; course ownership; CSRF; role escalation; reporting denominators. Each test uses its own temporary SQLite database and Flask test client.
