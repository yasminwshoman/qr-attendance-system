from flask import Blueprint, flash, g, jsonify, redirect, render_template, url_for
from database import get_db
from security import roles_required
from services.course_service import list_courses
from routes.courses import permitted_course
from routes.helpers import attendance_service, permitted_session
from services.errors import RuleError

bp = Blueprint('instructor', __name__, url_prefix='/instructor')


@bp.get('/')
@roles_required('instructor')
def dashboard():
    return render_template('dashboard.html',courses=list_courses(get_db(),g.user))


@bp.post('/courses/<int:course_id>/sessions')
@roles_required('instructor','admin')
def start_session(course_id):
    permitted_course(course_id,staff_only=True)
    try:
        sid = attendance_service().start_session(g.user,course_id)
        return redirect(url_for('instructor.session_page',sid=sid))
    except RuleError as error:
        flash(str(error),'danger')
        return redirect(url_for('courses.detail',course_id=course_id))


@bp.get('/sessions/<int:sid>')
@roles_required('instructor','admin')
def session_page(sid):
    attendance = permitted_session(sid)
    course = permitted_course(attendance['course_id'],staff_only=True)
    return render_template('attendance_session.html',attendance=attendance,course=course)


@bp.get('/sessions/<int:sid>/data')
@roles_required('instructor','admin')
def session_data(sid):
    permitted_session(sid)
    return jsonify(attendance_service().live_stats(sid))


@bp.post('/sessions/<int:sid>/close')
@roles_required('instructor','admin')
def close_session(sid):
    permitted_session(sid)
    attendance_service().close_session(g.user,sid)
    flash('Attendance session closed.', 'success')
    return redirect(url_for('instructor.session_page',sid=sid))
