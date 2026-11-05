# Use cases

```mermaid
flowchart LR
    Student([Student])
    Instructor([Instructor / TA])
    Admin([Course administrator])
    Operator([Local setup operator])
    subgraph Campus[QR Attendance System]
        Register[Register student account]
        Login[Sign in / sign out]
        OwnCourses[View enrolled courses]
        Scan[Scan QR or submit token]
        Validate[Validate signature, slot, deadline, enrollment, duplicate]
        History[View own history and percentages]
        Courses[View assigned courses and roster]
        Session[Start, display, close session]
        Monitor[Monitor live participation]
        Correct[Correct attendance with reason and audit]
        Reports[View course reports]
        Manage[Create courses, assign instructors, enroll students]
        Users[Manage user names and roles]
        Provision[Provision privileged user via CLI]
    end
    Student --> Register & Login & OwnCourses & Scan & History
    Scan --> Validate
    Instructor --> Login & Courses & Session & Monitor & Correct & Reports
    Admin --> Login & Manage & Users & Reports & Correct & Session
    Operator --> Provision
```
