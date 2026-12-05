from tests.attendance_base import AttendanceTestCase
from services.qr_service import QRTokenService
from services.attendance_service import AttendanceService
from services.errors import RuleError


class QRTokenTests(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        self.tokens = QRTokenService('test-secret', self.clock)
        self.service = AttendanceService(self.db, self.clock, self.tokens)
        self.sid = self.service.start_session(self.teacher, self.course)
        self.row = self.service.get_session(self.sid)

    def test_valid_at_zero_and_29_expired_at_30_new_token_valid(self):
        token = self.tokens.issue(self.row)
        self.tokens.validate(token, self.row)
        self.clock.advance(29)
        self.tokens.validate(token, self.row)
        self.clock.advance(1)
        with self.assertRaisesRegex(RuleError, 'QR code expired'):
            self.tokens.validate(token, self.row)
        fresh = self.tokens.issue(self.row)
        self.assertNotEqual(token, fresh)
        self.tokens.validate(fresh, self.row)

    def test_tampered_malformed_and_wrong_key(self):
        token = self.tokens.issue(self.row)
        payload, signature = token.split('.')
        altered = ('A' if signature[0] != 'A' else 'B') + signature[1:]
        for value in (
            payload +
            '.' +
            altered,
            'garbage',
            '',
            token +
            '.extra',
            'x' *
                2100):
            with self.subTest(value=value[:20]), self.assertRaisesRegex(RuleError, 'Invalid QR code'):
                self.tokens.validate(value, self.row)
        with self.assertRaises(RuleError):
            QRTokenService('wrong-key', self.clock).validate(token, self.row)

    def test_wrong_session_and_future_slot(self):
        token = self.tokens.issue(self.row)
        other = dict(self.row)
        other['id'] += 1
        with self.assertRaisesRegex(RuleError, 'Invalid QR code'):
            self.tokens.validate(token, other)
        self.clock.advance(30)
        future = self.tokens.issue(self.row)
        self.clock.advance(-30)
        with self.assertRaisesRegex(RuleError, 'Invalid QR code'):
            self.tokens.validate(future, self.row)

    def test_exact_session_deadline_and_closed_session(self):
        self.clock.advance(599)
        token = self.tokens.issue(self.row)
        self.tokens.validate(token, self.row)
        self.clock.advance(1)
        with self.assertRaisesRegex(RuleError, 'Attendance window ended'):
            self.tokens.validate(token, self.row)
        self.clock.advance(-1)
        closed = dict(self.row, status='closed')
        with self.assertRaisesRegex(RuleError, 'Attendance session closed'):
            self.tokens.validate(token, closed)
