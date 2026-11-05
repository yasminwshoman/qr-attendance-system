# Testing and demonstration evidence

## Final verification — 5 November 2026

Command (Windows):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Observed result: **40 tests passed in 18.784 seconds**. Runtime varies by machine. Python 3.13.1, Flask 3.1.2, Werkzeug 3.1.3, qrcode 8.2, SQLite via Python sqlite3. Tests never open the development DB. Each case uses TemporaryDirectory and a new database; foreign keys are enabled on every connection. Password hashing dominates runtime. No test waits for a real QR rotation/deadline; time rules use FakeClock. Event/barrier waits only coordinate real concurrent writes with bounded timeouts.

Delivery checks also passed: `pip check` found no broken requirements; the real `run.py` launcher served the landing page and locally bundled QR decoder on port 5000, and the test process was stopped afterward. Development demo initialization created five users, two courses and six completed sessions. Source ZIP integrity and an extracted-copy startup/login smoke check are part of packaging.

| Area | Test file | Story / important assertions |
|---|---|---|
| Authentication (6) | tests/test_auth.py | US-01–03: registration, hashes, duplicate email/ID, role injection, invalid input, login/logout, bad password, CSRF, anonymous access, privileged CLI |
| Courses (5) | tests/test_courses.py | US-03–05: semester uniqueness, enrollment duplicates/role, assignment permission, roster privacy, final admin/history guards, admin workflow |
| QR (4) | tests/test_qr_tokens.py | US-07: signature/tampering/wrong key, wrong session, future slot, 0/29/30 seconds, 599/600 seconds, closed state |
| Attendance (6) | tests/test_attendance.py | US-06/08/09: present/duplicate/DB constraint, enrollment timing, 599/600 deadline, early close, overlapping/expired sessions, role/ownership, live count |
| Reports (4) | tests/test_reports.py | US-10: active/zero denominator, 50% calculation, missing/expired/closed rows, late enrollment, staff authorization |
| Corrections (3) | tests/test_corrections.py | US-11: manual present/absent/restore, actor and status audit, immutable audit, cannot rescan after correction, reason/eligibility/permission, rollback if audit fails |
| HTTP/security/concurrency (8) | tests/test_integration.py | US-02/04–11: full real route flow, body student-ID ignored, JSON CSRF/malformed types, private headers, every session endpoint permission, individual student report, two concurrent submissions, lock wait crosses deadline, SQL injection and Jinja escaping |
| Setup/config (4) | tests/test_setup.py | US-13: seeded accounts/login/integrity, seed no-overwrite, environment secret required, email-domain restriction, clock microsecond precision |

## TDD record

Sprint 3 fake-clock QR/attendance tests were written and run before their service modules. The first run recorded two ModuleNotFoundError loader failures. The implementation then passed all 10 targeted tests. Sprint 4 repeated this sequence for report/correction tests (missing reporting module, then 7 passing targeted tests). These are the observed red/green results; no invented intermediate failing assertions or historical runs are claimed. Local Git commits preserve the sprint increments. UI and integration cases were added in Sprint 5.

## Browser verification

`tools/browser_smoke.py` passed with existing system Selenium and headless Chrome. It creates a temporary demo DB, starts an ephemeral localhost Werkzeug server, and tears both down. Observed successful checks:

- Landing and three-role login navigation; locally served Bootstrap/JavaScript/CSS.
- Bootstrap modal course creation using actual browser form submission.
- Instructor start, rendered SVG QR, server clock advanced by 30 seconds, automatic token/image refresh through polling.
- Actual SVG converted to PNG in browser canvas and decoded using the bundled html5-qrcode library; decoded token matches the server's token.
- Student AJAX check-in succeeds, duplicate produces the intended rejection.
- Live instructor present count, browser confirmation and early close.
- Manual correction form, visible audit and course report.
- 390-pixel viewport without page horizontal overflow on landing, student dashboard, scanner, history, course and report; wide layout at 1440 pixels.
- No unexpected severe browser console messages. The deliberate duplicate 409 is expected.

The browser run caught a CSP restriction on Blob image URLs used by the decoder. `img-src` now permits same-origin, data and Blob images while scripts remain same-origin. The complete browser run passed after this fix. A sample student-dashboard screenshot is generated under ignored `dist/qa/` in the workspace.

Optional reproduction in a separate QA virtual environment (Selenium is not an application dependency):

```powershell
python -m venv .qa-venv
.\.qa-venv\Scripts\python.exe -m pip install -r requirements.txt selenium
.\.qa-venv\Scripts\python.exe tools/browser_smoke.py
```

Selenium Manager may need internet to obtain a matching Chrome driver. `.qa-venv/` is ignored. The implementation run used the existing system Selenium and local application's dependency path; it did not add Selenium to the production requirements.

## Remaining manual checks

Real webcam capture, permission denial, autofocus/readability at classroom distance, and a phone's HTTPS camera behavior were **not** physically tested. The actual QR image decoder and submission pathway were browser-tested. For hardware verification:

1. On localhost or trusted HTTPS, sign in as a student, click Open camera, permit access, scan the instructor display, confirm success and that capture stops.
2. Deny permission, confirm helpful feedback, then use the token fallback.
3. Scan an expired code, scan after early close, and scan a course in which the student is not enrolled; check the rejection messages.
4. Resize the instructor display, verify QR is readable at a reasonable distance; use browser zoom if necessary.

The [README demonstration](../README.md) walks through enrollment, sessions, check-in, reporting, corrections and authorization. Rotating codes do not prove physical presence. Stretch features remain unimplemented.
