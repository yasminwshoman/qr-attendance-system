import secrets
import sqlite3
from database import transaction
from services.clock import timestamp
from services.course_service import authorized_course
from services.errors import RuleError
from services.qr_service import SLOT


class AttendanceService:
    def __init__(self, db, clock, tokens):
        self.db, self.clock, self.tokens = db, clock, tokens

    def get_session(self, sid):
        row = self.db.execute(
            'SELECT * FROM attendance_sessions WHERE id=?', (sid,)).fetchone()
        if row is None:
            raise RuleError('Invalid QR code.')
        return row

    def start_session(self, actor, course_id):
        with transaction(self.db):
            authorized_course(self.db, actor, course_id, staff_only=True)
            now = timestamp(self.clock)
            self.db.execute(
                "UPDATE attendance_sessions SET status='closed',closed_at=deadline_at "
                "WHERE course_id=? AND status='active' AND deadline_at<=?",
                (course_id,
                 now))
            if self.db.execute(
                "SELECT 1 FROM attendance_sessions WHERE course_id=? AND status='active'",
                (course_id,
                 )).fetchone():
                raise RuleError(
                    'An attendance session is already active for this course.')
            return self.db.execute(
                'INSERT INTO attendance_sessions '
                '(course_id,instructor_id,started_at,deadline_at,nonce) '
                'VALUES(?,?,?,?,?)',
                (course_id,
                 actor.id,
                 now,
                 now +
                 600_000_000,
                 secrets.token_urlsafe(24))).lastrowid

    def close_session(self, actor, sid):
        with transaction(self.db):
            row = self.get_session(sid)
            authorized_course(
                self.db,
                actor,
                row['course_id'],
                staff_only=True)
            self.db.execute(
                "UPDATE attendance_sessions SET status='closed',closed_at=? WHERE id=? AND status='active'",
                (min(
                    timestamp(
                        self.clock),
                    row['deadline_at']),
                    sid))

    def check_in(self, actor, token):
        if actor.role != 'student':
            raise RuleError('Only students can submit attendance.')
        payload = self.tokens.read(token)
        try:
            with transaction(self.db):
                row = self.get_session(payload['s'])
                # Read time AFTER acquiring the write lock, never before
                # waiting.
                now = timestamp(self.clock)
                self.tokens.validate(token, row, now)
                enrollment = self.db.execute(
                    'SELECT 1 FROM enrollments WHERE course_id=? AND student_id=? AND enrolled_at<=?',
                    (row['course_id'],
                     actor.id,
                     row['started_at'])).fetchone()
                if not enrollment:
                    raise RuleError('Student not enrolled in this course.')
                existing = self.db.execute(
                    'SELECT status FROM attendance_records WHERE session_id=? AND student_id=?',
                    (row['id'],
                     actor.id)).fetchone()
                if existing:
                    raise RuleError(
                        'Already marked present.'
                        if existing['status'] == 'present'
                        else 'Attendance was corrected by an instructor. '
                        'Please contact your instructor.')
                self.db.execute(
                    'INSERT INTO attendance_records '
                    '(session_id,student_id,status,marked_at,marking_method) '
                    "VALUES(?,?,'present',?,'qr')",
                    (row['id'],
                     actor.id,
                     now))
            return row['id']
        except sqlite3.IntegrityError:
            raise RuleError('Already marked present.') from None

    def live_stats(self, sid):
        row = self.get_session(sid)
        now = timestamp(self.clock)
        opened = row['status'] == 'active' and row['started_at'] <= now < row['deadline_at']
        roster = self.db.execute(
            "SELECT u.full_name,u.student_number,r.marked_at "
            "FROM attendance_records r JOIN users u ON u.id=r.student_id "
            "WHERE r.session_id=? AND r.status='present' "
            "ORDER BY r.marked_at,u.full_name",
            (sid,
             )).fetchall()
        total = self.db.execute(
            'SELECT COUNT(*) FROM enrollments WHERE course_id=? AND enrolled_at<=?',
            (row['course_id'],
             row['started_at'])).fetchone()[0]
        token = self.tokens.issue(row, now) if opened else None
        expires = min(row['deadline_at'], row['started_at'] +
                      ((now -
                        row['started_at']) //
                       SLOT +
                       1) *
                      SLOT) if opened else None
        return {
            'session_id': sid,
            'server_now': now / 1_000_000,
            'deadline': row['deadline_at'] / 1_000_000,
            'open': opened,
            'status': 'active' if opened else 'closed',
            'present': len(roster),
            'total': total,
            'percentage': round(
                len(roster) / total * 100,
                1) if total else None,
            'students': [
                dict(person) for person in roster],
            'token': token,
            'qr_expires': expires / 1_000_000 if expires else None,
            'qr_data': self.tokens.image_data(token) if token else None}

    def correct(self, actor, sid, student_id, new_status, reason):
        if new_status not in (
                'present', 'absent') or not 3 <= len(
                reason.strip()) <= 500:
            raise RuleError(
                'Choose present or absent and provide a reason (3–500 characters).')
        with transaction(self.db):
            attendance = self.get_session(sid)
            authorized_course(
                self.db,
                actor,
                attendance['course_id'],
                staff_only=True)
            enrolled = self.db.execute(
                'SELECT 1 FROM enrollments WHERE course_id=? AND student_id=? AND enrolled_at<=?',
                (attendance['course_id'],
                 student_id,
                 attendance['started_at'])).fetchone()
            if not enrolled:
                raise RuleError(
                    'Student was not enrolled when this session began.')
            record = self.db.execute(
                'SELECT * FROM attendance_records WHERE session_id=? AND student_id=?',
                (sid,
                 student_id)).fetchone()
            previous = record['status'] if record else 'absent'
            if previous == new_status:
                raise RuleError('Student already has this attendance status.')
            now = timestamp(self.clock)
            if record:
                rid = record['id']
                self.db.execute(
                    "UPDATE attendance_records SET status=?,marked_at=?,marking_method='manual' WHERE id=?",
                    (new_status,
                     now,
                     rid))
            else:
                rid = self.db.execute(
                    'INSERT INTO attendance_records '
                    '(session_id,student_id,status,marked_at,marking_method) '
                    "VALUES(?,?,?,?,'manual')",
                    (sid,
                     student_id,
                     new_status,
                     now)).lastrowid
            self.db.execute(
                'INSERT INTO attendance_corrections '
                '(attendance_record_id,instructor_id,previous_status,'
                'new_status,reason,corrected_at) '
                'VALUES(?,?,?,?,?,?)',
                (rid,
                 actor.id,
                 previous,
                 new_status,
                 reason.strip(),
                 now))

    def correction_history(self, sid):
        return self.db.execute(
            '''SELECT a.*,r.student_id,r.session_id,u.full_name AS student_name,
                 actor.full_name AS actor_name FROM attendance_corrections a
                 JOIN attendance_records r ON r.id=a.attendance_record_id
                 JOIN users u ON u.id=r.student_id JOIN users actor ON actor.id=a.instructor_id
                 WHERE r.session_id=? ORDER BY a.corrected_at DESC,a.id DESC''', (sid,)).fetchall()

    def eligible_roster(self, sid):
        attendance = self.get_session(sid)
        return self.db.execute(
            """SELECT u.id,u.full_name,u.student_number,COALESCE(r.status,'absent') AS attendance_status
                 FROM enrollments e JOIN users u ON u.id=e.student_id
                 LEFT JOIN attendance_records r ON r.student_id=u.id AND r.session_id=?
                 WHERE e.course_id=? AND e.enrolled_at<=? ORDER BY u.full_name""",
            (sid,
             attendance['course_id'],
             attendance['started_at'])).fetchall()
