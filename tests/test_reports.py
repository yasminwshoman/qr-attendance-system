from tests.attendance_base import AttendanceTestCase
from services.qr_service import QRTokenService
from services.attendance_service import AttendanceService
from services.reporting_service import AttendanceReportService
from services.course_service import enroll
from services.errors import RuleError


class ReportTests(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        self.tokens = QRTokenService('test-secret', self.clock)
        self.attendance = AttendanceService(self.db, self.clock, self.tokens)
        self.reports = AttendanceReportService(self.db, self.clock)

    def start(self):
        return self.attendance.start_session(self.teacher, self.course)

    def test_no_sessions_and_active_session_do_not_count(self):
        self.assertIsNone(
            self.reports.student_summary(
                self.student_id,
                self.course)['percentage'])
        sid = self.start()
        self.attendance.check_in(
            self.student, self.tokens.issue(
                self.attendance.get_session(sid)))
        self.assertEqual(
            self.reports.student_summary(
                self.student_id,
                self.course)['total'],
            0)

    def test_closed_and_expired_sessions_percentage_and_history(self):
        sid = self.start()
        self.attendance.check_in(
            self.student, self.tokens.issue(
                self.attendance.get_session(sid)))
        self.attendance.close_session(self.teacher, sid)
        self.clock.advance(1)
        self.start()
        self.clock.advance(600)
        report = self.reports.student_summary(self.student_id, self.course)
        self.assertEqual(
            (report['total'],
             report['attended'],
                report['missed'],
                report['percentage']),
            (2,
             1,
             1,
             50.0))
        self.assertEqual(len(self.reports.student_history(self.student_id)), 2)
        self.assertEqual(
            self.reports.course_report(
                self.teacher,
                self.course)[0]['attended'],
            1)

    def test_late_enrollment_earlier_session_excluded(self):
        sid = self.start()
        self.attendance.close_session(self.teacher, sid)
        self.clock.advance(1)
        newcomer = self.actor(self.user())
        enroll(self.db, self.admin, self.clock, self.course, newcomer.id)
        self.assertEqual(
            self.reports.student_summary(
                newcomer.id, self.course)['total'], 0)
        self.start()
        self.clock.advance(600)
        report = self.reports.student_summary(newcomer.id, self.course)
        self.assertEqual(
            (report['total'], report['missed'], report['percentage']), (1, 1, 0.0))

    def test_course_report_authorization(self):
        for actor in (self.student, self.actor(self.user('instructor'))):
            with self.assertRaises(RuleError):
                self.reports.course_report(actor, self.course)
