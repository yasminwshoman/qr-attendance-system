from tests.base import AppTestCase
from app import create_app
from services.clock import timestamp
from unittest.mock import patch


class SetupTests(AppTestCase):
    def test_seeded_accounts_hashes_courses_and_no_overwrite(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=['seed-demo'])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM users').fetchone()[0], 5)
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM attendance_sessions').fetchone()[0], 6)
        self.assertEqual(self.post('/login',
                                   {'email': 'admin@university.edu',
                                    'password': 'CampusDemo123!'}).status_code,
                         302)
        self.assertNotEqual(runner.invoke(args=['seed-demo']).exit_code, 0)
        self.assertEqual(self.db.execute(
            'PRAGMA foreign_keys').fetchone()[0], 1)
        self.assertEqual(self.db.execute(
            'PRAGMA integrity_check').fetchone()[0], 'ok')

    def test_factory_requires_environment_secret(self):
        with patch.dict('os.environ', {'SECRET_KEY': ''}):
            with self.assertRaisesRegex(RuntimeError, 'Set SECRET_KEY'):
                create_app()

    def test_university_email_domain(self):
        self.app.config['UNIVERSITY_EMAIL_DOMAIN'] = 'university.edu'
        data = {
            'full_name': 'New Student',
            'email': 'student@elsewhere.edu',
            'student_number': 'N100',
            'password': 'password123',
            'confirm_password': 'password123'}
        self.assertEqual(self.post('/register', data).status_code, 400)
        data['email'] = 'new@university.edu'
        self.assertEqual(self.post('/register', data).status_code, 302)

    def test_clock_microsecond_precision(self):
        start = timestamp(self.clock)
        self.clock.advance(0.000001)
        self.assertEqual(timestamp(self.clock), start + 1)
