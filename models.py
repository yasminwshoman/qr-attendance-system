"""Small domain objects; SQL access remains explicit and easy to explain."""
from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    id: int
    full_name: str
    email: str
    role: str
    student_number: str | None = None

    @classmethod
    def from_row(cls, row):
        return cls(**{key: row[key] for key in cls.__dataclass_fields__})


@dataclass(frozen=True)
class Course:
    id: int
    course_code: str
    name: str
    semester: str


@dataclass(frozen=True)
class Enrollment:
    course_id: int
    student_id: int
    enrolled_at: int


@dataclass(frozen=True)
class AttendanceSession:
    id: int
    course_id: int
    started_at: int
    deadline_at: int
    status: str

    def is_open(self, now):
        return self.status == 'active' and self.started_at <= now < self.deadline_at


@dataclass(frozen=True)
class AttendanceRecord:
    session_id: int
    student_id: int
    status: str
