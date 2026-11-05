# Phase 0 — Requirements and decisions

## Vision and problem
Replace paper registers with short-lived QR check-in, giving students clear attendance history and instructors live counts and auditable corrections. Stakeholders are students, instructors/TAs, course administrators, and university project assessors.

## Scope
The MVP uses Python, Flask Blueprints, Jinja2, Bootstrap 5, vanilla JavaScript, sqlite3, Werkzeug password hashing, qrcode, and unittest. No frontend build system, ORM, or separate database server is needed.

Functional requirements FR-01–FR-09: student-only public registration; controlled privileged provisioning; administrator course/instructor/enrollment management; assigned-instructor session creation; signed QR rotation; authenticated scanning; atomic duplicate rejection; live polling; corrections with reason and audit; completed-session reports. Admin user management includes names and role assignment with safeguards for existing relationships and the final administrator.

Nonfunctional requirements: parameterized SQL, foreign keys on every connection, CSRF on every mutation, ownership checks, bounded input, hashed passwords, environment secret, UTC timestamps, responsive accessible pages, no real-time sleeps in tests, reproducible local startup, and clear university documentation.

## Rules and assumptions
- All email addresses must have a valid email shape; an optional UNIVERSITY_EMAIL_DOMAIN environment setting restricts the institution. The university did not specify its domain.
- Course code is unique per semester; a course has at least one instructor. TAs use the instructor role.
- Administrator-managed enrollment is permanent in the MVP. Removal/re-enrollment and historical instructor reassignment are out of scope. This preserves enrollment history.
- Session interval is [start, start + 600 seconds). At exactly the deadline check-in fails, independently of UI timers.
- QR slots are relative to session start: [start + n*30, start + (n+1)*30). No previous-slot grace period. Tokens contain version, session, interval, and a per-session random nonce, signed with HMAC-SHA256 and a domain-separated secret.
- Closing early takes effect immediately. Only one active unexpired session per course; expired rows are closed before a replacement session is inserted.
- Reports include explicitly closed or expired sessions only, and only when enrolled_at <= started_at. Zero eligible sessions displays N/A. Missing rows and explicit absent rows count as missed.
- A student whose record was corrected to absent cannot rescan to overwrite the instructor's decision; only a correction restores it.
- Corrections require an enrolled-at-start student, a reason, and an assigned instructor or admin. Insert/update and immutable audit insertion share one transaction.
- UTC-aware Python clock values are stored as Unix microseconds in SQLite; presentation uses UTC labels. One injectable clock serves all time-sensitive logic.
- Secrets come from environment. The development launcher creates a local ignored secret file and passes it through the environment; production requires an explicit environment secret.

## Limitations / out of scope
Rotating QR codes reduce reuse but do not prove physical presence: a currently valid code can be shared remotely. No geolocation, absence warnings, CSV export, password recovery, email verification, institution SSO, or production hosting. Stretch features require separate approval. Camera testing requires localhost or HTTPS and a real camera. Public deployment requires HTTPS and secure cookies.

## Authorization
The user's explicit request to implement all sprints supersedes the pasted brief's phase/sprint approval pauses. All five increments proceed with reports and tests. No other unresolved product decisions block the MVP.
