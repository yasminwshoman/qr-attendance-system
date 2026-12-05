import tempfile
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from database import get_db, init_db
from models import User
from services.attendance_service import AttendanceService
from services.clock import FakeClock, timestamp
from services.course_service import create_course
from services.qr_service import QRTokenService


def before_scenario(context, _scenario):
    context.temp = tempfile.TemporaryDirectory()
    context.clock = FakeClock(datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc))
    context.app = create_app({
        'TESTING': True,
        'SECRET_KEY': 'gherkin-test-secret',
        'DATABASE': str(Path(context.temp.name) / 'gherkin.db'),
        'CLOCK': context.clock,
        'UNIVERSITY_EMAIL_DOMAIN': '',
    })
    context.ctx = context.app.app_context()
    context.ctx.push()
    init_db()
    context.db = get_db()

    def add_user(role, email, number=None):
        return context.db.execute(
            'INSERT INTO users(full_name,email,student_number,password_hash,role,created_at) '
            'VALUES(?,?,?,?,?,?)',
            (f'Gherkin {
                role.title()}',
                email,
                number,
                generate_password_hash('gherkin-password'),
                role,
                timestamp(
                context.clock)),
        ).lastrowid

    context.admin_id = add_user('admin', 'admin@gherkin.test')
    context.instructor_id = add_user('instructor', 'instructor@gherkin.test')
    context.student_id = add_user('student', 'student@gherkin.test', 'G1')
    context.admin = User.from_row(
        context.db.execute(
            'SELECT * FROM users WHERE id=?',
            (context.admin_id,
             )).fetchone())
    context.instructor = User.from_row(
        context.db.execute(
            'SELECT * FROM users WHERE id=?',
            (context.instructor_id,
             )).fetchone())
    context.student = User.from_row(
        context.db.execute(
            'SELECT * FROM users WHERE id=?',
            (context.student_id,
             )).fetchone())

    context.course_id = create_course(
        context.db,
        context.admin,
        context.clock,
        'GH101',
        'Gherkin Attendance',
        'Scenario testing',
        'Test 2026',
        context.instructor_id,
    )
    context.enrolled = True

    context.tokens = QRTokenService('gherkin-test-secret', context.clock)
    context.attendance = AttendanceService(
        context.db, context.clock, context.tokens)


def after_scenario(context, _scenario):
    context.ctx.pop()
    context.temp.cleanup()
