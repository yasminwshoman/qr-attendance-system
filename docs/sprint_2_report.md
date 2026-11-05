# Sprint 2 — Courses and enrollment

Implemented course creation with an instructor in one transaction, additional TA assignments, administrator-managed enrollment, scoped course listings/details, roster privacy, administrator user directory and guarded role changes. Stories US-03 (carried portion), US-04 and US-05 complete; backlog updated.

Files: services/course_service.py/errors.py; routes/admin.py/courses.py/instructor.py/student.py; templates/admin_dashboard.html/course_detail.html/dashboard.html; app.py; tests/test_courses.py/test_auth.py. Vendored Bootstrap/decoder and their licenses are now present in static/vendor.

Validation: authentication plus course tests: 11 passed. Includes per-semester uniqueness, duplicate enrollment, role validation, teacher ownership, student roster privacy, final administrator/relationship guards, and admin workflow.

Browser steps: sign in as admin, create a course with an instructor, enroll a registered student, optionally add another instructor. Instructor sees assigned course and roster; student sees only enrolled course and no class roster; another instructor receives 403.

Known issues: session/report links are wired in subsequent increments. No camera verification yet. No enrollment removal or instructor removal by design; history is retained. Local Git commit records the working increment.
