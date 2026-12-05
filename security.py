import hmac
import re
import secrets
from functools import wraps
from flask import abort, current_app, g, redirect, request, session, url_for
from database import get_db
from models import User


def csrf_token():
    if '_csrf' not in session:
        session['_csrf'] = secrets.token_urlsafe(32)
    return session['_csrf']


def load_user_and_check_csrf():
    g.user = None
    if session.get('user_id'):
        row = get_db().execute('SELECT * FROM users WHERE id=?',
                               (session['user_id'],)).fetchone()
        if row:
            g.user = User.from_row(row)
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        submitted = request.headers.get(
            'X-CSRF-Token') or request.form.get('csrf_token', '')
        expected = session.get('_csrf', '')
        if not expected or not hmac.compare_digest(expected, submitted):
            abort(
                400,
                description='Invalid or missing CSRF token. Reload the page and try again.')


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for('auth.login'))
            if roles and g.user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def valid_email(email):
    domain = current_app.config['UNIVERSITY_EMAIL_DOMAIN']
    return (len(email) <= 254 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email)
            and (not domain or email.rsplit('@', 1)[-1] == domain))
