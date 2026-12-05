"""Controlled sample-data provisioning; never run automatically at startup."""
import secrets
from werkzeug.security import generate_password_hash
from database import transaction
from services.clock import timestamp
from services.errors import RuleError


def seed_demo(db, clock, password):
    if not 8 <= len(password) <= 128:
        raise RuleError('Demo password must have 8–128 characters.')
    now = timestamp(clock)
    day = 86_400_000_000
    with transaction(db):
        if db.execute('SELECT 1 FROM users LIMIT 1').fetchone() or db.execute(
                'SELECT 1 FROM courses LIMIT 1').fetchone():
            raise RuleError(
                'Demo seed requires an empty database; existing data is preserved.')
        identities = [('Campus Admin', 'admin@university.edu', None, 'admin'),
                      ('Dr. Nadia Hassan', 'instructor@university.edu', None, 'instructor'),
                      ('Mariam Ali', 'student@university.edu', '2026001', 'student'),
                      ('Omar Khaled', 'omar@university.edu', '2026002', 'student'),
                      ('Youssef Ahmed', 'youssef@university.edu', '2026003', 'student')]
        ids = [
            db.execute(
                'INSERT INTO users '
                '(full_name,email,student_number,password_hash,role,created_at) '
                'VALUES(?,?,?,?,?,?)',
                (*identity[:3], generate_password_hash(password),
                 identity[3], now - 30 * day),
            ).lastrowid
            for identity in identities
        ]
        for code, name, description, offsets in [
            ('CS301', 'Software Engineering',
             'From requirements to working software. An Agile classroom.',
             [7, 5, 3, 1]),
            ('CS204', 'Database Systems',
             'Relational design, queries, and the foundations of reliable data.',
             [6, 2])]:
            cid = db.execute(
                'INSERT INTO courses(course_code,name,description,semester,created_at) VALUES(?,?,?,?,?)',
                (code,
                 name,
                 description,
                 'Fall 2026',
                 now -
                 25 *
                 day)).lastrowid
            db.execute(
                'INSERT INTO course_instructors(course_id,instructor_id) VALUES(?,?)',
                (cid,
                 ids[1]))
            students = ids[2:] if code == 'CS301' else ids[2:4]
            for uid in students:
                db.execute(
                    'INSERT INTO enrollments(course_id,student_id,enrolled_at) VALUES(?,?,?)',
                    (cid,
                     uid,
                     now -
                     21 *
                     day))
            for index, offset in enumerate(offsets):
                start = now - offset * day
                sid = db.execute(
                    "INSERT INTO attendance_sessions "
                    "(course_id,instructor_id,started_at,deadline_at,"
                    "closed_at,status,nonce) "
                    "VALUES(?,?,?,?,?,'closed',?)",
                    (cid,
                     ids[1],
                        start,
                        start +
                        600_000_000,
                        start +
                        600_000_000,
                        secrets.token_urlsafe(24))).lastrowid
                for position, uid in enumerate(students):
                    if (index + position) % 4 != 1:
                        db.execute(
                            'INSERT INTO attendance_records '
                            '(session_id,student_id,status,marked_at,'
                            "marking_method) VALUES(?,?,'present',?,'qr')",
                            (sid,
                             uid,
                             start +
                             60_000_000))
        return len(identities)
