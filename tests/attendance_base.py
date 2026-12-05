from tests.base import AppTestCase
from models import User
from services.course_service import create_course, enroll


class AttendanceTestCase(AppTestCase):
    def setUp(self):
        super().setUp()
        self.admin_id = self.user('admin')
        self.teacher_id = self.user('instructor')
        self.student_id = self.user()
        self.admin = self.actor(self.admin_id)
        self.teacher = self.actor(self.teacher_id)
        self.student = self.actor(self.student_id)
        self.course = create_course(
            self.db,
            self.admin,
            self.clock,
            'CS101',
            'Computer Science',
            '',
            'Fall 2026',
            self.teacher_id)
        enroll(self.db, self.admin, self.clock, self.course, self.student_id)

    def actor(self, uid):
        return User.from_row(
            self.db.execute(
                'SELECT * FROM users WHERE id=?', (uid,)).fetchone())
