import sqlite3
from database import transaction
from services.clock import timestamp
from services.errors import RuleError


def authorized_course(db, actor, course_id, staff_only=False):
    course = db.execute('SELECT * FROM courses WHERE id=?',
                        (course_id,)).fetchone()
    if course is None:
        raise RuleError('Course not found.')
    if actor.role == 'admin':
        return course
    if actor.role == 'instructor':
        allowed = db.execute(
            'SELECT 1 FROM course_instructors WHERE course_id=? AND instructor_id=?',
            (course_id,
             actor.id)).fetchone()
    else:
        allowed = not staff_only and db.execute(
            'SELECT 1 FROM enrollments WHERE course_id=? AND student_id=?',
            (course_id,
             actor.id)).fetchone()
    if not allowed:
        raise RuleError(
            'You do not have permission to manage or view this course.')
    return course


def list_courses(db, actor):
    if actor.role == 'admin':
        return db.execute(
            'SELECT * FROM courses ORDER BY semester DESC,course_code').fetchall()
    table, column = (
        'enrollments', 'student_id') if actor.role == 'student' else (
        'course_instructors', 'instructor_id')
    return db.execute(
        f'SELECT c.* FROM courses c JOIN {table} r ON r.course_id=c.id '
        f'WHERE r.{column}=? ORDER BY c.semester DESC,c.course_code',
        (actor.id,
         )).fetchall()


def require_role(db, uid, role):
    user = db.execute(
        'SELECT * FROM users WHERE id=? AND role=?', (uid, role)).fetchone()
    if user is None:
        raise RuleError(f'Select a valid {role}.')
    return user


def create_course(
        db,
        actor,
        clock,
        code,
        name,
        description,
        semester,
        instructor_id):
    if actor.role != 'admin':
        raise RuleError('Administrator access required.')
    code, name, description, semester = code.strip().upper(
    ), name.strip(), description.strip(), semester.strip()
    if not (1 <= len(code) <= 20 and 2 <= len(name) <= 120 and 1 <=
            len(semester) <= 40 and len(description) <= 1000):
        raise RuleError(
            'Provide a code, course name, semester and a description up to 1000 characters.')
    try:
        with transaction(db):
            require_role(db, instructor_id, 'instructor')
            cid = db.execute(
                'INSERT INTO courses(course_code,name,description,semester,created_at) VALUES(?,?,?,?,?)',
                (code,
                 name,
                 description,
                 semester,
                 timestamp(clock))).lastrowid
            db.execute(
                'INSERT INTO course_instructors(course_id,instructor_id) VALUES(?,?)',
                (cid,
                 instructor_id))
        return cid
    except sqlite3.IntegrityError:
        raise RuleError('That course code already exists in this semester.')


def enroll(db, actor, clock, course_id, student_id):
    if actor.role != 'admin':
        raise RuleError('Administrator access required.')
    authorized_course(db, actor, course_id)
    try:
        with transaction(db):
            require_role(db, student_id, 'student')
            db.execute(
                'INSERT INTO enrollments(course_id,student_id,enrolled_at) VALUES(?,?,?)',
                (course_id,
                 student_id,
                 timestamp(clock)))
    except sqlite3.IntegrityError:
        raise RuleError('Student is already enrolled.')


def update_user(db, actor, uid, name, role, number):
    if actor.role != 'admin':
        raise RuleError('Administrator access required.')
    if role not in (
            'student',
            'instructor',
            'admin') or not 2 <= len(
            name.strip()) <= 100:
        raise RuleError('Provide a valid name and role.')
    if role == 'student' and not 1 <= len(number.strip()) <= 40:
        raise RuleError('Students require a student ID (1–40 characters).')
    try:
        with transaction(db):
            row = db.execute(
                'SELECT * FROM users WHERE id=?', (uid,)).fetchone()
            if row is None:
                raise RuleError('User not found.')
            if role != row['role']:
                if row['role'] == 'admin' and db.execute(
                        "SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0] <= 1:
                    raise RuleError('Keep at least one administrator.')
                related = db.execute(
                    'SELECT 1 FROM enrollments WHERE student_id=? '
                    'UNION ALL SELECT 1 FROM course_instructors '
                    'WHERE instructor_id=? '
                    'UNION ALL SELECT 1 FROM attendance_sessions '
                    'WHERE instructor_id=? '
                    'UNION ALL SELECT 1 FROM attendance_corrections '
                    'WHERE instructor_id=?',
                    (uid,
                     uid,
                     uid,
                     uid)).fetchone()
                if related:
                    raise RuleError(
                        'Role cannot change while the user has course or attendance relationships.')
            db.execute(
                'UPDATE users SET full_name=?,role=?,student_number=? WHERE id=?',
                (name.strip(),
                 role,
                 number.strip() or None,
                 uid))
    except sqlite3.IntegrityError:
        raise RuleError('Student ID already belongs to another user.')
