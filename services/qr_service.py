"""Signed, session-relative 30-second QR tokens, without clock grace periods."""
import base64
import hmac
import json
import re
from io import BytesIO
import qrcode
from qrcode.image.svg import SvgPathImage
from services.clock import timestamp
from services.errors import RuleError

SLOT = 30_000_000


def encode(raw):
    return base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')


class QRTokenService:
    def __init__(self, secret, clock):
        self.key = hmac.digest(
            str(secret).encode(),
            b'campus-attendance-qr-v1',
            'sha256')
        self.clock = clock

    @staticmethod
    def require_open(attendance, now):
        if attendance['status'] != 'active':
            raise RuleError('Attendance session closed.')
        if now >= attendance['deadline_at']:
            raise RuleError('Attendance window ended.')
        if now < attendance['started_at']:
            raise RuleError('Invalid QR code.')

    def issue(self, attendance, now=None):
        now = timestamp(self.clock) if now is None else now
        self.require_open(attendance, now)
        payload = {
            'v': 1,
            's': attendance['id'],
            'i': (
                now -
                attendance['started_at']) //
            SLOT,
            'n': attendance['nonce']}
        body = encode(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(
                    ',',
                    ':')).encode())
        return body + '.' + \
            encode(hmac.digest(self.key, body.encode(), 'sha256'))

    def read(self, token):
        if not isinstance(token, str) or len(token) > 2048:
            raise RuleError('Invalid QR code.')
        try:
            body, signature = token.split('.')
            if not re.fullmatch(
                    r'[A-Za-z0-9_-]+',
                    body) or not re.fullmatch(
                    r'[A-Za-z0-9_-]{43}',
                    signature):
                raise ValueError
            expected = encode(hmac.digest(self.key, body.encode(), 'sha256'))
            if not hmac.compare_digest(expected, signature):
                raise ValueError
            payload = json.loads(base64.urlsafe_b64decode(
                body + '=' * (-len(body) % 4)))
            if not isinstance(payload, dict) or set(
                    payload) != {'v', 's', 'i', 'n'}:
                raise ValueError
            if any(type(payload[key]) is not int for key in ('v', 's', 'i')):
                raise ValueError
            if payload['v'] != 1 or payload['s'] < 1 or not 0 <= payload['i'] < 20 or not isinstance(
                    payload['n'], str):
                raise ValueError
            return payload
        except (ValueError, TypeError, UnicodeError):
            raise RuleError('Invalid QR code.') from None

    def validate(self, token, attendance, now=None):
        payload = self.read(token)
        now = timestamp(self.clock) if now is None else now
        if payload['s'] != attendance['id'] or not hmac.compare_digest(
                payload['n'], attendance['nonce']):
            raise RuleError('Invalid QR code.')
        self.require_open(attendance, now)
        start = attendance['started_at'] + payload['i'] * SLOT
        if now < start:
            raise RuleError('Invalid QR code.')
        if now >= start + SLOT:
            raise RuleError('QR code expired.')
        return payload

    @staticmethod
    def image_data(token):
        """SVG requires no Pillow dependency; qrcode draws trusted path data."""
        image = qrcode.make(
            token,
            image_factory=SvgPathImage,
            box_size=8,
            border=4)
        buffer = BytesIO()
        image.save(buffer)
        return 'data:image/svg+xml;base64,' + \
            base64.b64encode(buffer.getvalue()).decode('ascii')
