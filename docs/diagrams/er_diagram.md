# Entity relationship diagram

Integer timestamps are UTC Unix microseconds. SQLite foreign keys are enabled per connection; history deletions are restricted. See schema.sql for all CHECK constraints, indexes and audit-protection triggers.

```mermaid
erDiagram
    users ||--o{ course_instructors : teaches
    courses ||--|{ course_instructors : assigned
    users ||--o{ enrollments : enrolls
    courses ||--o{ enrollments : contains
    courses ||--o{ attendance_sessions : holds
    users ||--o{ attendance_sessions : starts
    attendance_sessions ||--o{ attendance_records : records
    users ||--o{ attendance_records : attends
    attendance_records ||--o{ attendance_corrections : audited_by
    users ||--o{ attendance_corrections : corrects
    users {
        integer id PK
        text full_name
        text email UK
        text student_number UK "nullable for staff"
        text password_hash
        text role "student, instructor, admin"
        integer created_at
    }
    courses {
        integer id PK
        text course_code "unique together with semester"
        text name
        text description
        text semester
        integer created_at
    }
    course_instructors {
        integer id PK
        integer course_id FK "unique together with instructor_id"
        integer instructor_id FK
    }
    enrollments {
        integer id PK
        integer course_id FK "unique together with student_id"
        integer student_id FK
        integer enrolled_at
    }
    attendance_sessions {
        integer id PK
        integer course_id FK "one active row per course"
        integer instructor_id FK
        integer started_at
        integer deadline_at "start plus 600 seconds"
        integer closed_at "nullable when active"
        text status "active, closed"
        text nonce
    }
    attendance_records {
        integer id PK
        integer session_id FK "unique together with student_id"
        integer student_id FK
        text status "present, absent"
        integer marked_at
        text marking_method "qr, manual"
    }
    attendance_corrections {
        integer id PK
        integer attendance_record_id FK
        integer instructor_id FK "instructor or authorized admin actor"
        text previous_status
        text new_status
        text reason
        integer corrected_at
    }
```
