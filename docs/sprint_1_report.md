# Sprint 1 — Foundation and authentication

Implemented a Flask factory, foreign-key-enabled SQLite schema, OOP domain objects, UTC clock, student-only registration, Werkzeug hashes, signed sessions, login/logout, CSRF, controlled admin/instructor CLI provisioning, reusable templates, and basic role dashboard.

Stories: US-01 and US-02 complete; US-03 provisioning complete, administrator editing is carried into the course-management increment so relationship guards can be tested alongside courses.

Files: app.py, config.py, database.py, schema.sql, models.py, security.py, run.py, routes/auth.py, services/clock.py, templates/base.html/index.html/login.html/register.html/dashboard.html/error.html, static/css/style.css, static/js/main.js, tests/base.py/test_auth.py, requirements.txt, .gitignore.

Validation: `python -m unittest tests.test_auth -v`: 6 tests passed. Covers registration/hash, public role injection, duplicate email/ID, invalid input, login/logout, incorrect password, anonymous access, CSRF, controlled provisioning. Sandbox process helper failed after setup; tests succeeded using the approved unsandboxed runner.

Browser steps: run the local launcher; register a student, sign in, see dashboard; sign out. Create a privileged account using CLI then sign in. Missing assignment is expected at this increment.

Known issues: course pages and attendance are subsequent increments; local vendor assets downloaded during integration. No claim of camera verification. Backlog updated. Local commit records this increment.
