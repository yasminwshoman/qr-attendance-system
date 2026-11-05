# Sprint plan

| Sprint | Goal / stories | Working deliverable | Verification | Depends on |
|---|---|---|---|---|
| 1 | Foundation and authentication, US-01–03 | DB, factory, registration/login/logout, role dashboards, CLI provisioning | Auth, schema, CSRF, access checks | Phase 0 |
| 2 | Courses and enrollment, US-04–05 | Admin course creation, instructor assignment, enrollments, authorized detail | Duplicate course/enrollment, ownership, student access | 1 |
| 3 | QR attendance, US-06–09 | Signed rotating QR, 10-minute sessions, scanner, duplicate-safe check-in, live polling | Fake clock red/green tests at exact boundaries; transaction behavior | 2 |
| 4 | Reports and corrections, US-10–11 | Student history, eligible percentages, instructor report, manual changes and audit | Late enrollment, N/A, missed rows, permissions, immutable audit | 3 |
| 5 | Integration and delivery, US-12–13 | Responsive local assets, demo seed, README, diagrams, security tests and final run | Full unittest suite, real HTTP smoke; manual camera checklist | 4 |

Definition of done: acceptance criteria covered by code and relevant tests; increment runnable; report records changed files, checks, browser steps and issues; backlog updated; local Git commit when safe. Original approval gates were waived by the user's all-sprints request. Optional stretch features remain unstarted.
