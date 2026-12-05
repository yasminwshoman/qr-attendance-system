import sqlite3
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db
from security import roles_required, valid_email
from services.clock import timestamp

bp = Blueprint('auth', __name__)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        number = request.form.get('student_number', '').strip()
        password = request.form.get('password', '')
        if not (2 <= len(name) <= 100 and valid_email(email) and 1 <= len(number) <= 40
                and 8 <= len(password) <= 128 and password == request.form.get('confirm_password')):
            flash(
                'Enter a name, valid university email, student ID, and matching passwords (8–128 characters).',
                'danger')
            return render_template('register.html'), 400
        try:
            get_db().execute(
                'INSERT INTO users(full_name,email,student_number,password_hash,role,created_at) VALUES(?,?,?,?,?,?)',
                (name,
                 email,
                 number,
                 generate_password_hash(password),
                 'student',
                 timestamp(
                     current_app.extensions['clock'])))
        except sqlite3.IntegrityError:
            flash('Email or student ID already registered.', 'danger')
            return render_template('register.html'), 409
        flash('Account created. Please sign in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('register.html')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        row = get_db().execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if len(password) <= 128 and row and check_password_hash(
                row['password_hash'], password):
            session.clear()
            session['user_id'] = row['id']
            session.permanent = True
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
        return render_template('login.html'), 401
    return render_template('login.html')


@bp.post('/logout')
@roles_required()
def logout():
    session.clear()
    return redirect(url_for('index'))
