from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from werkzeug.security import generate_password_hash
from app import create_app
from database import get_db, init_db
from services.clock import FakeClock, timestamp


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.clock = FakeClock(
            datetime(
                2026,
                1,
                1,
                10,
                0,
                tzinfo=timezone.utc))
        self.app = create_app({'TESTING': True,
                               'SECRET_KEY': 'test-secret-only',
                               'DATABASE': str(Path(self.temp.name) / 'test.db'),
                               'CLOCK': self.clock,
                               'UNIVERSITY_EMAIL_DOMAIN': ''})
        self.ctx = self.app.app_context()
        self.ctx.push()
        init_db()
        self.db = get_db()
        self.client = self.app.test_client()

    def tearDown(self):
        self.ctx.pop()
        self.temp.cleanup()

    def user(self, role='student', email=None, number=None):
        suffix = self.db.execute(
            'SELECT COUNT(*) FROM users').fetchone()[0] + 1
        return self.db.execute(
            'INSERT INTO users(full_name,email,student_number,password_hash,role,created_at) VALUES(?,?,?,?,?,?)',
            (f'Test User {suffix}',
             email or f'user{suffix}@uni.edu',
             number or (
                f'S{suffix}' if role == 'student' else None),
                generate_password_hash('password123'),
                role,
                timestamp(
                self.clock))).lastrowid

    def sign_in(self, uid):
        with self.client.session_transaction() as session:
            session.clear()
            session['user_id'] = uid
            session['_csrf'] = 'test-csrf'

    def post(self, url, data=None, **kwargs):
        with self.client.session_transaction() as session:
            session.setdefault('_csrf', 'test-csrf')
            token = session['_csrf']
        return self.client.post(
            url, data={**(data or {}), 'csrf_token': token}, **kwargs)
