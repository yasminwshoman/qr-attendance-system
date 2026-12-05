from tests.base import AppTestCase
from werkzeug.security import check_password_hash


class AuthTests(AppTestCase):
    def registration(self, **overrides):
        return self.post('/register',
                         {'full_name': 'Alice Student',
                          'email': 'alice@uni.edu',
                          'student_number': 'S100',
                          'password': 'password123',
                          'confirm_password': 'password123',
                          **overrides})

    def test_registration_hashes_password_and_ignores_public_role(self):
        self.assertEqual(self.registration(role='admin').status_code, 302)
        row = self.db.execute('SELECT * FROM users').fetchone()
        self.assertEqual(row['role'], 'student')
        self.assertTrue(
            check_password_hash(
                row['password_hash'],
                'password123'))

    def test_duplicate_email_and_student_number(self):
        self.registration()
        self.assertEqual(
            self.registration(
                email='ALICE@uni.edu',
                student_number='S200').status_code,
            409)
        self.assertEqual(
            self.registration(
                email='other@uni.edu').status_code,
            409)

    def test_invalid_registration(self):
        self.assertEqual(
            self.registration(
                confirm_password='different').status_code,
            400)
        self.assertEqual(self.registration(email='bad').status_code, 400)

    def test_login_logout_and_wrong_password(self):
        self.user(email='alice@uni.edu')
        self.assertEqual(self.post(
            '/login', {'email': 'alice@uni.edu', 'password': 'wrong'}).status_code, 401)
        self.assertEqual(self.post('/login',
                                   {'email': 'alice@uni.edu',
                                    'password': 'password123'}).status_code,
                         302)
        self.assertEqual(
            self.client.get(
                '/dashboard',
                follow_redirects=True).status_code,
            200)
        self.assertEqual(self.post('/logout').status_code, 302)
        self.assertEqual(self.client.get('/dashboard').status_code, 302)

    def test_csrf_required_and_anonymous_redirect(self):
        self.assertEqual(self.client.post('/login', data={}).status_code, 400)
        self.assertEqual(self.client.get('/dashboard').status_code, 302)

    def test_controlled_provisioning(self):
        result = self.app.test_cli_runner().invoke(
            args=[
                'create-user',
                '--name',
                'Admin User',
                '--email',
                'admin@uni.edu',
                '--role',
                'admin',
                '--password',
                'password123'])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.db.execute(
            'SELECT role FROM users').fetchone()[0], 'admin')
