from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from tests.attendance_base import AttendanceTestCase
from database import connect
from services.qr_service import QRTokenService
from services.attendance_service import AttendanceService
from services.errors import RuleError


class IntegrationTests(AttendanceTestCase):
    def login(self, uid):
        email = self.db.execute(
            'SELECT email FROM users WHERE id=?', (uid,)).fetchone()[0]
        return self.post('/login', {'email': email, 'password': 'password123'})

    def test_complete_http_workflow_and_account_identity(self):
        self.assertEqual(self.login(self.teacher_id).status_code, 302)
        response = self.post(f'/instructor/courses/{self.course}/sessions')
        self.assertEqual(response.status_code, 302)
        page = response.headers['Location']
        self.assertEqual(self.client.get(page).status_code, 200)
        data = self.client.get(page + '/data').get_json()
        self.assertTrue(data['qr_data'].startswith(
            'data:image/svg+xml;base64,'))
        self.login(self.student_id)
        self.assertEqual(self.client.get('/student/scan').status_code, 200)
        with self.client.session_transaction() as session:
            csrf = session['_csrf']
        response = self.client.post(
            '/student/scan',
            json={
                'token': data['token'],
                'student_id': self.teacher_id},
            headers={
                'X-CSRF-Token': csrf})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()['message'],
            'Attendance marked successfully.')
        self.assertEqual(
            self.db.execute('SELECT student_id FROM attendance_records').fetchone()[0],
            self.student_id)
        self.assertEqual(self.post(
            '/student/scan', {'token': data['token']}).status_code, 409)
        self.login(self.teacher_id)
        stats = self.client.get(page + '/data').get_json()
        self.assertEqual((stats['present'], stats['total']), (1, 1))
        self.assertEqual(self.post(page + '/close').status_code, 302)
        self.assertIsNone(self.client.get(page + '/data').get_json()['token'])
        self.assertEqual(self.post(page + '/corrections',
                                   {'student_id': self.student_id,
                                    'status': 'absent',
                                    'reason': 'Register checked'}).status_code,
                         302)
        self.assertIn(
            b'Register checked',
            self.client.get(
                page +
                '/corrections').data)
        self.assertEqual(self.client.get(
            f'/courses/{self.course}/report').status_code, 200)
        self.login(self.student_id)
        self.assertIn(b'Absent', self.client.get('/student/history').data)
        self.assertEqual(
            self.client.get(
                '/dashboard',
                follow_redirects=True).status_code,
            200)

    def test_every_staff_session_endpoint_checks_ownership_and_student_role(
            self):
        self.sign_in(self.teacher_id)
        response = self.post(f'/instructor/courses/{self.course}/sessions')
        page = response.headers['Location']
        for uid in (self.student_id, self.user('instructor')):
            self.sign_in(uid)
            for url in (page, page + '/data', page + '/corrections',
                        f'/courses/{self.course}/report'):
                self.assertEqual(self.client.get(url).status_code, 403, url)
            self.assertEqual(self.post(page + '/close').status_code, 403)
            self.assertEqual(
                self.post(
                    page +
                    '/corrections',
                    {}).status_code,
                403)
            self.assertEqual(self.post(
                f'/instructor/courses/{self.course}/sessions').status_code, 403)

    def test_json_csrf_invalid_payload_and_private_headers(self):
        self.sign_in(self.student_id)
        self.assertEqual(
            self.client.post(
                '/student/scan',
                json={
                    'token': 'x'}).status_code,
            400)
        for payload in (
            [], {
                'token': None}, {
                'token': 123}, {
                'token': {}}, 'token'):
            response = self.client.post(
                '/student/scan',
                json=payload,
                headers={
                    'X-CSRF-Token': 'test-csrf'})
            self.assertEqual(response.status_code, 409)
        response = self.client.get('/student/scan')
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertIn("frame-ancestors 'none'",
                      response.headers['Content-Security-Policy'])

    def test_concurrent_checkin_writes_exactly_one_record(self):
        tokens = QRTokenService('test-secret', self.clock)
        service = AttendanceService(self.db, self.clock, tokens)
        sid = service.start_session(self.teacher, self.course)
        token = tokens.issue(service.get_session(sid))
        barrier = Barrier(2)

        def checkin():
            db = connect(self.app.config['DATABASE'])
            try:
                barrier.wait(timeout=5)
                try:
                    AttendanceService(
                        db, self.clock, tokens).check_in(
                        self.student, token)
                    return 'accepted'
                except RuleError as error:
                    return str(error)
            finally:
                db.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: checkin(), range(2)))
        self.assertCountEqual(results, ['accepted', 'Already marked present.'])
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM attendance_records').fetchone()[0], 1)

    def test_time_is_checked_after_waiting_for_write_lock(self):
        tokens = QRTokenService('test-secret', self.clock)
        service = AttendanceService(self.db, self.clock, tokens)
        sid = service.start_session(self.teacher, self.course)
        self.clock.advance(599)
        token = tokens.issue(service.get_session(sid))
        attempting = Event()

        class ObservedConnection:
            def __init__(self, db):
                self.db = db

            def execute(self, sql, *args):
                if sql == 'BEGIN IMMEDIATE':
                    attempting.set()
                return self.db.execute(sql, *args)

            def __getattr__(self, key):
                return getattr(self.db, key)

        def checkin():
            db = connect(self.app.config['DATABASE'])
            try:
                try:
                    AttendanceService(
                        ObservedConnection(db),
                        self.clock,
                        tokens).check_in(
                        self.student,
                        token)
                except RuleError as error:
                    return str(error)
            finally:
                db.close()
        self.db.execute('BEGIN IMMEDIATE')
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(checkin)
            try:
                self.assertTrue(attempting.wait(timeout=5))
                self.clock.advance(1)
            finally:
                self.db.commit()
            self.assertEqual(
                future.result(
                    timeout=5),
                'Attendance window ended.')

    def test_seed_command_is_atomic_and_refuses_existing_data(self):
        result = self.app.test_cli_runner().invoke(args=['seed-demo'])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn('requires an empty database', result.output)
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM users').fetchone()[0], 3)

    def test_sql_injection_and_template_escaping(self):
        self.assertEqual(self.post(
            '/login', {'email': "' OR 1=1 --", 'password': 'password123'}).status_code, 401)
        self.db.execute('UPDATE courses SET name=? WHERE id=?',
                        ('<script>alert(1)</script>', self.course))
        self.sign_in(self.student_id)
        response = self.client.get(f'/courses/{self.course}')
        self.assertIn(b'&lt;script&gt;', response.data)
        self.assertNotIn(b'<script>alert(1)</script>', response.data)

    def test_individual_student_report_scoped_to_course_and_staff(self):
        self.sign_in(self.teacher_id)
        url = f'/courses/{self.course}/students/{self.student_id}/history'
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(
            f'/courses/{self.course}/students/{self.teacher_id}/history').status_code, 404)
        self.sign_in(self.user('instructor'))
        self.assertEqual(self.client.get(url).status_code, 403)
        self.sign_in(self.student_id)
        self.assertEqual(self.client.get(url).status_code, 403)
