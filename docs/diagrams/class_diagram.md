# Classes and services

Domain models are small immutable dataclasses. User is loaded for HTTP authorization; other dataclasses document domain data without an ORM. Flask request handlers call services using an explicit sqlite3 connection and injected clock. SQL is kept visible for teaching.

```mermaid
classDiagram
    class User {
        +int id
        +str full_name
        +str email
        +str role
        +str student_number
        +from_row(row) User
    }
    class Course {
        +int id
        +str course_code
        +str name
        +str semester
    }
    class Enrollment {
        +int course_id
        +int student_id
        +int enrolled_at
    }
    class AttendanceSession {
        +int id
        +int course_id
        +int started_at
        +int deadline_at
        +str status
        +is_open(now) bool
    }
    class AttendanceRecord {
        +int session_id
        +int student_id
        +str status
    }
    class SystemClock {
        +now() datetime
    }
    class FakeClock {
        +datetime current_time
        +now() datetime
        +advance(seconds)
    }
    class QRTokenService {
        +clock
        +issue(session, now) str
        +read(token) dict
        +validate(token, session, now) dict
        +require_open(session, now)
        +image_data(token) str
    }
    class AttendanceService {
        +db
        +clock
        +tokens
        +start_session(actor, course_id) int
        +close_session(actor, sid)
        +check_in(actor, token) int
        +live_stats(sid) dict
        +correct(actor, sid, student_id, status, reason)
        +correction_history(sid) list
        +eligible_roster(sid) list
    }
    class AttendanceReportService {
        +db
        +clock
        +student_history(student_id, course_id) list
        +student_summary(student_id, course_id) dict
        +course_report(actor, course_id) list
    }
    User "1" -- "0..*" Enrollment
    Course "1" -- "0..*" Enrollment
    Course "1" -- "0..*" AttendanceSession
    AttendanceSession "1" -- "0..*" AttendanceRecord
    User "1" -- "0..*" AttendanceRecord
    AttendanceService --> QRTokenService : validates
    AttendanceService ..> User : authorizes
    AttendanceReportService ..> User : authorizes
    QRTokenService ..> SystemClock : production
    QRTokenService ..> FakeClock : tests
    AttendanceService ..> SystemClock
    AttendanceReportService ..> SystemClock
```
