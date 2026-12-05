# Campus · QR Attendance System

A complete university Flask project: student registration, role dashboards, administrator course/enrollment management, signed rotating QR attendance, browser scanning, live participation, completed-session reports, and audited manual corrections.

**Stack:** Python 3.11+, Flask, Jinja2, sqlite3/SQLite, Werkzeug, qrcode, Bootstrap 5 and vanilla JavaScript. No Node, ORM, Docker or database service. Bootstrap and the QR decoder are bundled under `static/vendor`, including licenses, for offline runtime. Internet is needed only for initial Python installation.

## Run on Windows (PowerShell)

From this folder:

```powershell
.\setup.ps1 -Demo
.\start.ps1
```

Open **http://127.0.0.1:5000**. If PowerShell blocks scripts, use the direct commands below; no execution-policy change is necessary.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app run:local_app init-db
.\.venv\Scripts\python.exe -m flask --app run:local_app seed-demo
.\.venv\Scripts\python.exe run.py
```

Dependencies and sample data are already prepared in the delivered workspace. To run that workspace immediately, use `.\.venv\Scripts\python.exe run.py`. The portable ZIP includes source and bundled frontend assets; install Python packages after extracting it.

## Run on macOS / Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app run:local_app init-db
.venv/bin/python -m flask --app run:local_app seed-demo
.venv/bin/python run.py
```

The launcher initializes missing tables without deleting existing data and creates an ignored, persistent `instance/development-secret`. Debug mode is off. Stop the server with Ctrl+C. The seed command requires an empty database and refuses to overwrite existing accounts or courses. Repeat normal startup with `run.py`; do not repeat the seed command.

## Local sample accounts

The explicit `seed-demo` command creates these accounts, two courses and six completed attendance sessions relative to the current date. It does not run automatically at startup.

| Role | Email | Password |
|---|---|---|
| Administrator | admin@university.edu | CampusDemo123! |
| Instructor | instructor@university.edu | CampusDemo123! |
| Student (Mariam) | student@university.edu | CampusDemo123! |
| Student (Omar) | omar@university.edu | CampusDemo123! |
| Student (Youssef) | youssef@university.edu | CampusDemo123! |

For a blank installation omit `seed-demo` and provision an administrator:

```powershell
.\.venv\Scripts\python.exe -m flask --app run:local_app create-user --role admin --name "Course Admin" --email admin@your-university.edu
```

The password is prompted and confirmed without echo. Use `--role instructor` to provision teaching staff. Public registration always creates students. Admins may change unassigned users' roles and names; changes that would invalidate course/history relationships or remove the final admin are rejected. Public users cannot select privileged roles.

## Five-minute demonstration

1. Sign in as administrator. Open CS301, inspect instructor assignments and enrollment. Create a new course with an assigned instructor; enroll any registered student. Additional instructors/TAs can be assigned.
2. Sign in as the instructor in a normal browser window. Open CS301 → **Start session**. A large QR, 30-second QR countdown, ten-minute deadline, live count and roster appear.
3. Sign in as `student@university.edu` in a different browser/profile or private window. Open **Scan QR**. Grant camera access and scan the instructor's display. With one laptop, expand **Token fallback for development** on the instructor page, copy, and paste into the student's token field.
4. Confirm “Attendance marked successfully.” Instructor participation updates within three seconds. Repeat submission: “Already marked present.” An old token fails after its 30-second interval.
5. Close the session. Further check-ins fail immediately. View the course report. Student dashboard/history includes the completed session.
6. Open the session's **Correct attendance**, select a student, change to absent and supply a reason. Restore present with another reason. Review the audit and updated percentages.
7. Try a staff URL as a student or unassigned instructor to demonstrate authorization.

Camera use needs **localhost or HTTPS**. A phone opening your laptop's plain HTTP LAN address is not localhost and generally cannot use the camera. For a no-HTTPS laptop demonstration use two profiles and token fallback; for a phone-camera demonstration serve through a trusted HTTPS endpoint. The launcher intentionally binds to localhost.

## Exact business rules

- Every session lasts 600 seconds unless staff closes it early. Check-in is valid on `[started_at, deadline_at)`: second 599 is valid, second 600 is rejected.
- QR slots are relative to session start: `[start + n×30s, start + (n+1)×30s)`. Second 29 uses the first code; second 30 requires the new code. There is no previous-code grace period.
- HMAC-SHA256 authenticates the versioned session/slot/random-nonce payload. The backend uses its injected UTC clock, validates enrollment at session start, and takes the student identity from the authenticated session.
- `BEGIN IMMEDIATE` serializes writes. Time is read after obtaining the lock. A DB `UNIQUE(session_id, student_id)` constraint prevents race-condition duplicates.
- An expired row may still store `active` until the next session start; every acceptance check, report, live endpoint and displayed status uses the effective deadline. Starting a replacement closes expired rows atomically.
- Percentages use **completed** sessions (explicitly closed or at/past deadline), only when enrolled at session start. No eligible sessions → **N/A**. No record means absent. Active sessions do not affect percentages.
- Manual corrections require eligible enrollment, ownership/admin permission, a changed status and a reason. Record and audit writes commit together. Audit entries cannot be updated/deleted through SQLite. Students cannot rescan over a manually corrected absent record.
- Enrollment/assignment removal is deliberately omitted to preserve historical eligibility. UTC-aware clock values are stored as Unix microseconds; UI labels use UTC.

Rotating QR codes reduce simple reuse but **cannot prove physical classroom presence**. A currently valid token can be shared remotely. Location checks, absence-limit warnings and CSV export are unimplemented stretch features requiring separate approval.

## Run, test, deploy

### Local Flask run

On Windows, create and install the environment, initialize SQLite, optionally seed the demo accounts, and start the app:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SECRET_KEY = "<generate-a-random-secret>"
.\.venv\Scripts\python.exe -m flask --app run:local_app init-db
.\.venv\Scripts\python.exe -m flask --app run:local_app seed-demo
.\.venv\Scripts\python.exe run.py
```

Set `COOKIE_SECURE=1` only when the app is served through HTTPS.
The development launcher uses `instance/attendance.db`; it does not replace an existing database.

### Docker

Build and run the Gunicorn production-style container:

```powershell
docker build -t qr-attendance .
docker run --rm -p 5000:5000 `
  -e SECRET_KEY="<generate-a-random-secret>" `
  -e COOKIE_SECURE=0 `
  qr-attendance
```

The container expects the `PORT` environment variable on hosted platforms.
It defaults to port 5000 locally.

Initialize or seed a persistent container database by mounting a volume:

```powershell
docker run --rm -v qr-attendance-instance:/app/instance `
  -e SECRET_KEY="<generate-a-random-secret>" `
  qr-attendance flask --app run:local_app init-db

docker run --rm -v qr-attendance-instance:/app/instance `
  -e SECRET_KEY="<generate-a-random-secret>" `
  qr-attendance flask --app run:local_app seed-demo
```

Run the container later with `-v qr-attendance-instance:/app/instance`.
Do not bake a secret or runtime database into the image.

### Tests and lint

Run the complete unittest suite and enforce the coverage threshold:

```powershell
python -m flake8 app.py config.py database.py models.py security.py run.py routes services tests features tools
python -m coverage run -m unittest discover -v
python -m coverage report --fail-under=80
python -m behave
```

The unit suite uses temporary SQLite databases and `FakeClock`.
The Behave suite also uses `FakeClock` to test exact QR and attendance deadlines.

### Render deployment

The repository includes [render.yaml](render.yaml), which uses the Dockerfile and mounts a persistent disk at `/app/instance`.
Set `SECRET_KEY` to a generated secret, `COOKIE_SECURE=1`, and optionally `UNIVERSITY_EMAIL_DOMAIN` in the Render environment.
Render supplies HTTPS, so session cookies can use `COOKIE_SECURE=1`.

After deployment, initialize the database and create a real administrator with a strong password through the Render shell:

```sh
flask --app run:local_app init-db
flask --app run:local_app create-user --role admin --name "Course Admin" --email admin@your-university.edu
```

Do not use the demo seed command or demo password in production.
If demo accounts were used for initial testing, change or remove them and replace them with institution-owned accounts before public use.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

All tests use temporary SQLite databases. FakeClock tests advance time without sleeping. Coverage includes auth/CSRF, ownership, exact QR/deadline boundaries, malformed/tampered/future tokens, enrollment, concurrent submissions, waiting across the deadline, completed-session reporting, audit immutability/rollback, and the full HTTP workflow.

Optional browser QA is in `tools/browser_smoke.py`. It requires Selenium and Chrome in a separate QA environment and is not required to run the app. It starts and stops an ephemeral localhost server with a temporary seeded database; exercises the actual bundled QR decoder, forms, AJAX, polling and mobile widths. Physical webcam permission/hardware remains a manual check. See [testing evidence](docs/testing.md).

## Layout and project documents

```text
app.py, config.py, database.py, models.py, security.py, schema.sql
run.py, setup.ps1, start.ps1, requirements.txt
routes/          auth, admin, courses, instructor, student
services/        clock, course rules, QR, attendance, reporting, demo seed
templates/       reusable Jinja2 views for all three roles
static/          CSS, JavaScript, locally vendored libraries/licenses
tests/           isolated unittest suites
docs/            requirements, stories, backlog, architecture, sprint reports
docs/diagrams/   ER, use cases, class diagram (Mermaid Markdown)
tools/           asset download, optional browser QA, source ZIP packaging
instance/        ignored runtime database and local secret
```

Start with [requirements](docs/requirements.md), [architecture/schema decisions](docs/architecture.md), [user stories](docs/user_stories.md), [backlog](docs/product_backlog.md), [sprint plan](docs/sprint_plan.md) and five `docs/sprint_*_report.md` files. Planning and each sprint are committed locally; no repository has been pushed to a remote. The direct all-sprints request superseded the pasted approval pauses. The ZIP is source-only; the working directory contains the local Git history. To initialize history after extracting the ZIP, run `git init`, `git add .`, then `git commit -m "Initial project"`.

## Configuration and troubleshooting

`SECRET_KEY` is required by `create_app`; `run.py` supplies a generated development-only fallback. For a deployment, set a strong random secret in the environment, enable HTTPS and `COOKIE_SECURE=1`, and use a suitable production WSGI server. `.env.example` documents settings; files named `.env` are not automatically loaded. Optional `UNIVERSITY_EMAIL_DOMAIN` limits new registrations/provisioning to a specified domain (e.g. `university.edu`). Blank allows any valid email shape because no institution domain was specified.

If port 5000 is occupied, stop the existing process or run `python -m flask --app run:local_app run --port 5001` with your environment's Python executable. SQLite lives at `instance/attendance.db`. Stop the app before copying it for backup. Keep the secret stable across restarts or existing logins/tokens will become invalid. Do not publish the local demo accounts or development secret.

Source ZIP: after staging/committing source, run `python tools/package_project.py` to create `dist/qr-attendance-system.zip`. The ZIP excludes `.venv`, runtime database, secrets, caches, and Git metadata. `tools/fetch_assets.py` can re-download pinned frontend assets if needed; normal runtime uses the included copies.

## Upstream references

[Flask security](https://flask.palletsprojects.com/en/stable/web-security/), [Bootstrap distribution](https://getbootstrap.com/docs/5.3/getting-started/download/), [html5-qrcode API](https://scanapp.org/html5-qrcode-docs/docs/apis/classes/Html5Qrcode), [Selenium Chrome documentation](https://www.selenium.dev/documentation/webdriver/browsers/chrome/). Bootstrap is MIT licensed; html5-qrcode includes its Apache license and upstream notices in the distribution.
