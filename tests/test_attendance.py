import sqlite3
from tests.attendance_base import AttendanceTestCase
from services.qr_service import QRTokenService
from services.attendance_service import AttendanceService
from services.course_service import enroll
from services.errors import RuleError


class AttendanceTests(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        self.tokens = QRTokenService('test-secret', self.clock)
        self.service = AttendanceService(self.db, self.clock, self.tokens)
        self.sid = self.service.start_session(self.teacher, self.course)

    def token(self):
        return self.tokens.issue(self.service.get_session(self.sid))

    def test_success_duplicate_and_unique_constraint(self):
        token = self.token()
        self.service.check_in(self.student, token)
        with self.assertRaisesRegex(RuleError, 'Already marked present'):
            self.service.check_in(self.student, token)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO attendance_records "
                "(session_id,student_id,status,marked_at,marking_method) "
                "VALUES(?,?,'present',0,'qr')",
                (self.sid,
                 self.student_id))
        self.assertEqual(self.service.live_stats(self.sid)['present'], 1)

    def test_unenrolled_and_enrolled_after_start_rejected(self):
        outsider = self.actor(self.user())
        with self.assertRaisesRegex(RuleError, 'Student not enrolled'):
            self.service.check_in(outsider, self.token())
        self.clock.advance(1)
        enroll(self.db, self.admin, self.clock, self.course, outsider.id)
        with self.assertRaisesRegex(RuleError, 'Student not enrolled'):
            self.service.check_in(outsider, self.token())

    def test_599_accepted_600_rejected(self):
        self.clock.advance(599)
        token = self.token()
        self.service.check_in(self.student, token)
        self.clock.advance(1)
        with self.assertRaisesRegex(RuleError, 'Attendance window ended'):
            self.service.check_in(self.student, token)

    def test_early_close_immediate(self):
        token = self.token()
        self.service.close_session(self.teacher, self.sid)
        with self.assertRaisesRegex(RuleError, 'Attendance session closed'):
            self.service.check_in(self.student, token)

    def test_only_one_active_and_expired_session_replaced(self):
        with self.assertRaisesRegex(RuleError, 'already active'):
            self.service.start_session(self.teacher, self.course)
        self.clock.advance(600)
        fresh = self.service.start_session(self.teacher, self.course)
        self.assertNotEqual(self.sid, fresh)
        self.assertEqual(
            self.service.get_session(
                self.sid)['status'],
            'closed')

    def test_cross_course_and_role_authorization(self):
        other = self.actor(self.user('instructor'))
        for actor in (other, self.student):
            with self.assertRaises(RuleError):
                self.service.start_session(actor, self.course)
            with self.assertRaises(RuleError):
                self.service.close_session(actor, self.sid)
        with self.assertRaises(RuleError):
            self.service.check_in(self.teacher, self.token())
