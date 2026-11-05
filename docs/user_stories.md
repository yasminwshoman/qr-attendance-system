# User stories and acceptance criteria

| ID | As a… I want… so that… | Acceptance criteria |
|---|---|---|
| US-01 | Student: register so I can access attendance | Name, valid unique email, unique student number, matching 8+ character password; hash stored; public role always student; invalid input rejected. |
| US-02 | User: sign in/out so my data is private | Correct credentials establish a fresh session; incorrect credentials fail; POST logout clears session; protected views require login; mutations require CSRF. |
| US-03 | Administrator: provision and manage users so privileges are controlled | CLI creates privileged accounts; admin can update name/role; public role escalation impossible; relationship guards and final-admin guard enforced. |
| US-04 | Administrator: create courses and assign instructors so teaching is organized | Code unique per semester; instructor role validated; code/name/semester required; assigned instructor can read course; unrelated instructor cannot. |
| US-05 | Administrator: enroll students so eligible students can check in | Student role verified; unique enrollment timestamp recorded; roster shown; unrelated student cannot view course. |
| US-06 | Instructor: start/close sessions so check-in lasts ten minutes | Assigned-course permission; one active session; deadline exactly 600 seconds; early close immediately effective; expired session can be replaced. |
| US-07 | Instructor: show rotating QR so old codes expire | Signed nonce-bearing session token; slots relative to session start; valid at seconds 0 and 29, invalid at 30; fresh token at 30; image and countdown refresh automatically. |
| US-08 | Student: scan/check in so attendance is recorded | Camera and text fallback; authenticated identity only; invalid/expired/closed/late/unenrolled codes rejected; database unique record; repeat rejection message; clear success feedback. |
| US-09 | Instructor: see live participation so I can monitor class | Poll every few seconds; present/eligible count and percentage; roster; deadline countdown; server stops issuing QR at close/deadline. |
| US-10 | Student/instructor: view history and percentages so I can track attendance | Completed sessions only; enrolled at session start only; implicit absence counts; zero denominator N/A; individual histories list dates/status and missed count. |
| US-11 | Instructor/admin: correct attendance so mistakes are auditable | Assigned permission; enrolled-at-start student; present/absent and reason required; restore supported; record and actor/previous/new/reason/time audit committed atomically; audit visible to staff. |
| US-12 | User: use responsive pages so laptop/mobile demos work | Role navigation, clear forms/errors, accessible labels, local Bootstrap and QR decoder, scanner secure-context feedback; no JS build step. |
| US-13 | Assessor: run a documented project so I can evaluate it | Isolated unittest DBs, fake clock, seed command, startup scripts, requirements, README, ER/use case/class diagrams, five sprint reports and local Git history. |

Traceability: sprint reports map stories to files and tests; test names describe acceptance cases. Stretch absence warnings, CSV, and location are not in the MVP.
