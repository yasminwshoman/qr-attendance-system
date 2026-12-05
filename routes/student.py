from flask import Blueprint, current_app, flash, g, jsonify, render_template, request
from database import get_db
from security import roles_required
from services.course_service import list_courses
from routes.helpers import attendance_service
from services.errors import RuleError
from services.reporting_service import AttendanceReportService
from routes.courses import permitted_course

bp = Blueprint('student', __name__, url_prefix='/student')


@bp.get('/')
@roles_required('student')
def dashboard():
    courses = list_courses(get_db(), g.user)
    reports = AttendanceReportService(
        get_db(), current_app.extensions['clock'])
    return render_template(
        'dashboard.html',
        courses=courses,
        summaries=[
            reports.student_summary(
                g.user.id,
                c['id']) for c in courses],
        recent=reports.student_history(
            g.user.id)[
            :6])


@bp.get('/history')
@roles_required('student')
def history():
    course_id = request.args.get('course_id', type=int)
    course = permitted_course(course_id) if course_id is not None else None
    reports = AttendanceReportService(
        get_db(), current_app.extensions['clock'])
    return render_template(
        'attendance_history.html',
        recent=reports.student_history(
            g.user.id,
            course_id),
        course=course)


@bp.route('/scan', methods=['GET', 'POST'])
@roles_required('student')
def scan():
    if request.method == 'POST':
        payload = request.get_json(
            silent=True) if request.is_json else request.form
        token = (
            payload or {}).get(
            'token',
            '') if isinstance(
            payload,
            dict) or not request.is_json else ''
        try:
            attendance_service().check_in(
                g.user, token.strip() if isinstance(
                    token, str) else token)
            message, status = 'Attendance marked successfully.', 200
        except RuleError as error:
            message, status = str(error), 409
        if request.is_json:
            return jsonify(ok=status == 200, message=message), status
        flash(message, 'success' if status == 200 else 'danger')
        return render_template('scan_qr.html'), status
    return render_template('scan_qr.html')
