# Sprint 3 — Dynamic QR attendance

US-06–09 complete: instructor-owned ten-minute sessions; early close; atomic prevention of overlapping sessions; HMAC-SHA256, random nonce and 30-second session-relative tokens; qrcode SVG rendering; authenticated student camera scanner and identical-validation text fallback; UNIQUE-protected check-in; three-second polling with expiry-triggered refresh; eligible live roster/count/percentage and server-derived UI countdowns. Backlog updated.

Files: services/qr_service.py/attendance_service.py, routes/helpers.py/instructor.py/student.py, templates/attendance_session.html/scan_qr.html, static/js/qr_scanner.js/session_timer.js, tests/attendance_base.py/test_qr_tokens.py/test_attendance.py.

TDD: tests were added before QR/attendance service implementations. First run failed to import the not-yet-existing QR service (2 loader errors). After implementation all 10 targeted tests passed, without sleeps. Tests check seconds 0/29/30 and 599/600, future/tampered/wrong-session tokens, early close, duplicates plus DB uniqueness, enrollment timing, role/ownership, and replacement of expired sessions. This is a recorded red/green cycle, not a claim of unobserved earlier test runs.

Browser steps: instructor → course → Start session; use a different browser profile to sign in as enrolled student, scan or copy/paste token; observe success and live count. Repeat submission for duplicate rejection. Save a token, let QR rotate, submit old token for expiry rejection; close session for immediate rejection. Exact time boundaries are automated with FakeClock.

Known issues: physical webcam permission/decode and visual browser behavior require manual verification on localhost/HTTPS; no real camera is available in this run. Reporting/correction links are completed next. A currently valid token can be shared remotely; rotation does not establish physical presence. Local Git commit records this increment.
