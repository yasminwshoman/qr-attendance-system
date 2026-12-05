from tests.base import AppTestCase
from models import User
from services.course_service import create_course, enroll, update_user
from services.errors import RuleError


class CourseTests(AppTestCase):
    def setUp(self):
        super().setUp()
        self.admin = self.user('admin')
        self.teacher = self.user('instructor')
        self.student = self.user()
        self.actor = User.from_row(
            self.db.execute(
                'SELECT * FROM users WHERE id=?',
                (self.admin,
                 )).fetchone())
        self.course = create_course(
            self.db,
            self.actor,
            self.clock,
            'CS101',
            'Computer Science',
            'Intro',
            'Fall 2026',
            self.teacher)

    def test_course_unique_per_semester(self):
        with self.assertRaises(RuleError):
            create_course(
                self.db,
                self.actor,
                self.clock,
                'cs101',
                'Duplicate',
                '',
                'Fall 2026',
                self.teacher)
        create_course(
            self.db,
            self.actor,
            self.clock,
            'CS101',
            'Next offering',
            '',
            'Spring 2027',
            self.teacher)

    def test_enrollment_duplicate_and_nonstudent(self):
        enroll(self.db, self.actor, self.clock, self.course, self.student)
        with self.assertRaises(RuleError):
            enroll(self.db, self.actor, self.clock, self.course, self.student)
        with self.assertRaises(RuleError):
            enroll(self.db, self.actor, self.clock, self.course, self.teacher)

    def test_role_and_course_ownership(self):
        other = self.user('instructor')
        for uid, code in [(self.teacher, 200), (other, 403),
                          (self.student, 403)]:
            self.sign_in(uid)
            self.assertEqual(self.client.get(
                f'/courses/{self.course}').status_code, code)
        enroll(self.db, self.actor, self.clock, self.course, self.student)
        self.sign_in(self.student)
        response = self.client.get(f'/courses/{self.course}')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'Enrolled students', response.data)
        self.assertEqual(self.post('/admin/courses', {}).status_code, 403)

    def test_user_management_relationship_and_last_admin_guards(self):
        with self.assertRaises(RuleError):
            update_user(
                self.db,
                self.actor,
                self.admin,
                'Admin User',
                'instructor',
                '')
        with self.assertRaises(RuleError):
            update_user(
                self.db,
                self.actor,
                self.teacher,
                'Teacher User',
                'admin',
                '')
        update_user(
            self.db,
            self.actor,
            self.student,
            'Student User',
            'instructor',
            '')
        self.assertEqual(
            self.db.execute(
                'SELECT role FROM users WHERE id=?',
                (self.student,
                 )).fetchone()[0],
            'instructor')

    def test_admin_workflow_and_dashboard_pages(self):
        self.sign_in(self.admin)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.post(
            f'/admin/courses/{self.course}/enroll', {'student_id': self.student}).status_code, 302)
        self.assertEqual(self.client.get(
            f'/courses/{self.course}').status_code, 200)
