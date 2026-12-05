"""Application factory. Run via run.py or flask --app app run."""
from datetime import datetime, timezone
from pathlib import Path
import os
import click
from flask import Flask, g, redirect, render_template, url_for
from werkzeug.security import generate_password_hash
from config import Config
from database import close_db, get_db, init_db
from security import csrf_token, load_user_and_check_csrf, roles_required, valid_email
from services.clock import SystemClock, timestamp


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY'),
        DATABASE=str(
            Path(
                app.instance_path) /
            'attendance.db'))
    if test_config:
        app.config.update(test_config)
    if not app.config['SECRET_KEY']:
        raise RuntimeError(
            'Set SECRET_KEY in the environment, or use python run.py for local development.')
    Path(app.instance_path).mkdir(exist_ok=True)
    app.extensions['clock'] = app.config.get('CLOCK') or SystemClock()
    app.teardown_appcontext(close_db)
    app.before_request(load_user_and_check_csrf)
    app.jinja_env.globals['csrf_token'] = csrf_token
    app.jinja_env.filters['utc'] = lambda value: datetime.fromtimestamp(
        value / 1_000_000,
        timezone.utc).strftime('%d %b %Y, %H:%M:%S UTC') if value is not None else '—'
    from routes.auth import bp as auth_bp
    app.register_blueprint(auth_bp)
    from routes.admin import bp as admin_bp
    from routes.courses import bp as courses_bp
    from routes.instructor import bp as instructor_bp
    from routes.student import bp as student_bp
    for blueprint in (admin_bp, courses_bp, instructor_bp, student_bp):
        app.register_blueprint(blueprint)

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/favicon.ico')
    def favicon():
        return app.send_static_file('favicon.svg')

    @app.get('/dashboard')
    @roles_required()
    def dashboard():
        return redirect(url_for(f'{g.user.role}.dashboard'))

    @app.after_request
    def response_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; connect-src 'self'; media-src 'self' blob:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; "
            "form-action 'self'"
        )
        return response

    for code in (400, 403, 404, 409, 413, 500):
        app.register_error_handler(
            code,
            lambda error: (
                render_template(
                    'error.html',
                    error=error),
                error.code))

    @app.cli.command('init-db')
    def initialize():
        init_db()
        click.echo('Database initialized (existing data preserved).')

    @app.cli.command('create-user')
    @click.option('--name', prompt=True)
    @click.option('--email', prompt=True)
    @click.option('--role',
                  type=click.Choice(['admin', 'instructor']), prompt=True)
    @click.password_option()
    def create_user(name, email, role, password):
        email = email.strip().lower()
        if not (2 <= len(name.strip()) <= 100 and valid_email(
                email) and 8 <= len(password) <= 128):
            raise click.ClickException(
                'Invalid name/email or password length (8–128).')
        import sqlite3
        try:
            get_db().execute(
                'INSERT INTO users(full_name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)',
                (name.strip(),
                 email,
                 generate_password_hash(password),
                 role,
                 timestamp(
                    app.extensions['clock'])))
        except sqlite3.IntegrityError:
            raise click.ClickException('Email is already registered.')
        click.echo(f'{role.title()} created.')

    @app.cli.command('seed-demo')
    @click.option('--password',
                  default='CampusDemo123!',
                  show_default=True,
                  help='Shared password for local sample accounts only.')
    def seed_demo_command(password):
        from services.demo_service import seed_demo
        from services.errors import RuleError
        try:
            count = seed_demo(get_db(), app.extensions['clock'], password)
        except RuleError as error:
            raise click.ClickException(str(error))
        click.echo(
            f'Created {count} demo users and 2 courses. '
            'Emails: admin@university.edu, instructor@university.edu, '
            'student@university.edu. Use the supplied demo password.')

    return app
