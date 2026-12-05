import sqlite3
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for
from database import get_db, transaction
from security import roles_required
from services import course_service
from services.errors import RuleError

bp = Blueprint('admin', __name__, url_prefix='/admin')


def integer_field(name):
    try:
        return int(request.form.get(name, ''))
    except ValueError:
        raise RuleError('Select a valid user.')


@bp.get('/')
@roles_required('admin')
def dashboard():
    db = get_db()
    return render_template('admin_dashboard.html', courses=course_service.list_courses(
        db, g.user), users=db.execute('SELECT * FROM users ORDER BY full_name').fetchall())


@bp.post('/courses')
@roles_required('admin')
def create_course():
    try:
        cid = course_service.create_course(
            get_db(), g.user, current_app.extensions['clock'], request.form.get(
                'course_code', ''), request.form.get(
                'name', ''), request.form.get(
                'description', ''), request.form.get(
                    'semester', ''), integer_field('instructor_id'))
        flash('Course created.', 'success')
        return redirect(url_for('courses.detail', course_id=cid))
    except RuleError as error:
        flash(str(error), 'danger')
        return redirect(url_for('admin.dashboard'))


@bp.post('/courses/<int:course_id>/enroll')
@roles_required('admin')
def enroll(course_id):
    try:
        course_service.enroll(
            get_db(),
            g.user,
            current_app.extensions['clock'],
            course_id,
            integer_field('student_id'))
        flash('Student enrolled.', 'success')
    except RuleError as error:
        flash(str(error), 'danger')
    return redirect(url_for('courses.detail', course_id=course_id))


@bp.post('/courses/<int:course_id>/instructors')
@roles_required('admin')
def assign(course_id):
    try:
        db = get_db()
        course_service.authorized_course(db, g.user, course_id)
        with transaction(db):
            uid = integer_field('instructor_id')
            course_service.require_role(db, uid, 'instructor')
            db.execute(
                'INSERT INTO course_instructors(course_id,instructor_id) VALUES(?,?)',
                (course_id,
                 uid))
        flash('Instructor assigned.', 'success')
    except (RuleError, sqlite3.IntegrityError) as error:
        flash(str(error) if isinstance(error, RuleError)
              else 'Instructor is already assigned.', 'danger')
    return redirect(url_for('courses.detail', course_id=course_id))


@bp.post('/users/<int:uid>')
@roles_required('admin')
def edit_user(uid):
    try:
        course_service.update_user(
            get_db(), g.user, uid, request.form.get(
                'full_name', ''), request.form.get(
                'role', ''), request.form.get(
                'student_number', ''))
        flash('User updated.', 'success')
    except RuleError as error:
        flash(str(error), 'danger')
    return redirect(url_for('admin.dashboard'))
