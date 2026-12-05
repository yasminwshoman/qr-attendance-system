from flask import Blueprint, abort, current_app, g, render_template
from database import get_db
from security import roles_required
from services.course_service import authorized_course
from services.errors import RuleError
from services.clock import timestamp
from services.reporting_service import AttendanceReportService

bp = Blueprint('courses', __name__, url_prefix='/courses')


def permitted_course(course_id, staff_only=False):
    try:
        return authorized_course(get_db(), g.user, course_id, staff_only)
    except RuleError as error:
        abort(403, description=str(error))


@bp.get('/<int:course_id>')
@roles_required()
def detail(course_id):
    course = permitted_course(course_id)
    db = get_db()
    roster = db.execute(
        'SELECT u.id,u.full_name,u.student_number,e.enrolled_at '
        'FROM enrollments e JOIN users u ON u.id=e.student_id '
        'WHERE e.course_id=? ORDER BY u.full_name',
        (course_id,
         )).fetchall() if g.user.role != 'student' else []
    instructors = db.execute(
        'SELECT u.full_name FROM course_instructors ci JOIN users u ON u.id=ci.instructor_id WHERE ci.course_id=?',
        (course_id,
         )).fetchall()
    sessions = db.execute(
        'SELECT * FROM attendance_sessions WHERE course_id=? ORDER BY started_at DESC,id DESC',
        (course_id,
         )).fetchall()
    now = timestamp(current_app.extensions['clock'])
    sessions = [{**dict(row), 'status': 'closed' if row['deadline_at']
                 <= now else row['status']} for row in sessions]
    users = db.execute(
        'SELECT * FROM users ORDER BY full_name').fetchall() if g.user.role == 'admin' else []
    return render_template(
        'course_detail.html',
        course=course,
        roster=roster,
        instructors=instructors,
        sessions=sessions,
        users=users)


@bp.get('/<int:course_id>/report')
@roles_required('instructor', 'admin')
def report(course_id):
    course = permitted_course(course_id, staff_only=True)
    reports = AttendanceReportService(
        get_db(), current_app.extensions['clock'])
    return render_template(
        'attendance_report.html',
        course=course,
        report=reports.course_report(
            g.user,
            course_id))


@bp.get('/<int:course_id>/students/<int:student_id>/history')
@roles_required('instructor', 'admin')
def student_report(course_id, student_id):
    course = permitted_course(course_id, staff_only=True)
    person = get_db().execute(
        'SELECT u.id,u.full_name,u.student_number '
        'FROM enrollments e JOIN users u ON u.id=e.student_id '
        'WHERE e.course_id=? AND e.student_id=?',
        (course_id,
         student_id)).fetchone()
    if person is None:
        abort(404)
    reports = AttendanceReportService(
        get_db(), current_app.extensions['clock'])
    return render_template(
        'student_report.html',
        course=course,
        person=person,
        summary=reports.student_summary(
            student_id,
            course_id),
        recent=reports.student_history(
            student_id,
            course_id))
