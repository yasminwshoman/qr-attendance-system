# Sprint 4 — Reporting and manual corrections

US-10 and US-11 complete. Student dashboard percentages and recent history, full/filterable history, course reports for instructors/admins, implicit absences, enrollment-at-start denominators, effective expiry/closed status, reason-required manual mark/absent/restore, immutable audit entries, and prevention of QR rescanning over an absent correction. Record and audit writes are atomic. Backlog updated.

Files: services/reporting_service.py/attendance_service.py; routes/student.py/instructor.py/courses.py; templates/_history_table.html/attendance_history.html/attendance_report.html/attendance_corrections.html; tests/test_reports.py/test_corrections.py.

TDD: reporting/correction tests were written first; initial run produced two missing-module loader errors before implementation. After implementation, all 7 targeted tests passed. Covers zero/active-session denominator, 50% attended/missed case, expired and explicitly closed sessions, late enrollment exclusion, report access, mark/absent/restore, audit contents/immutability, unauthorized edits, invalid reasons and rollback when audit insertion deliberately fails.

Browser steps: close a session, view course report, verify student dashboard/history. Open session → Correct attendance; mark a student present with a reason, absent with a reason, then restore. Review the visible audit trail and confirm student percentages update. Other instructors and students must receive 403 for correction/report pages.

Known issues: visual/camera testing remains manual. The MVP deliberately retains enrollment/assignment history and does not expose deletion. All mandatory business workflows now exist; integrated HTTP/security/concurrency tests, sample data and final documentation are Sprint 5. Local Git commit records this increment.
