import sqlite3
from tests.attendance_base import AttendanceTestCase
from services.qr_service import QRTokenService
from services.attendance_service import AttendanceService
from services.reporting_service import AttendanceReportService
from services.errors import RuleError


class CorrectionTests(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        self.tokens = QRTokenService('test-secret', self.clock)
        self.service = AttendanceService(self.db, self.clock, self.tokens)
        self.sid = self.service.start_session(self.teacher, self.course)

    def test_mark_absent_restore_and_full_audit(self):
        self.service.correct(
            self.teacher,
            self.sid,
            self.student_id,
            'present',
            'Paper register verified')
        self.service.correct(
            self.teacher,
            self.sid,
            self.student_id,
            'absent',
            'Wrong register entry')
        with self.assertRaisesRegex(RuleError, 'corrected by an instructor'):
            self.service.check_in(
                self.student, self.tokens.issue(
                    self.service.get_session(
                        self.sid)))
        self.service.correct(
            self.admin,
            self.sid,
            self.student_id,
            'present',
            'Student appeal verified')
        audit = self.service.correction_history(self.sid)
        self.assertEqual(len(audit), 3)
        self.assertEqual({(row['previous_status'], row['new_status']) for row in audit}, {
                         ('absent', 'present'), ('present', 'absent')})
        self.assertEqual(audit[0]['instructor_id'], self.admin_id)
        self.service.close_session(self.teacher, self.sid)
        self.assertEqual(
            AttendanceReportService(
                self.db,
                self.clock).student_summary(
                self.student_id,
                self.course)['percentage'],
            100)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('DELETE FROM attendance_corrections')

    def test_unauthorized_invalid_reason_and_non_enrolled(self):
        for actor in (self.student, self.actor(self.user('instructor'))):
            with self.assertRaises(RuleError):
                self.service.correct(
                    actor,
                    self.sid,
                    self.student_id,
                    'present',
                    'Valid reason')
        with self.assertRaises(RuleError):
            self.service.correct(
                self.teacher,
                self.sid,
                self.student_id,
                'present',
                ' ')
        with self.assertRaises(RuleError):
            self.service.correct(
                self.teacher,
                self.sid,
                self.user(),
                'present',
                'Valid reason')
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM attendance_records').fetchone()[0], 0)

    def test_audit_failure_rolls_back_record_change(self):
        self.db.execute(
            "CREATE TRIGGER fail_audit BEFORE INSERT ON attendance_corrections "
            "BEGIN SELECT RAISE(ABORT,'Simulated audit failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.service.correct(
                self.teacher,
                self.sid,
                self.student_id,
                'present',
                'Verified in class')
        self.assertEqual(self.db.execute(
            'SELECT COUNT(*) FROM attendance_records').fetchone()[0], 0)
