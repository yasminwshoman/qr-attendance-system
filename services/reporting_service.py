"""Reports count only completed sessions eligible at enrollment time."""
from services.clock import timestamp
from services.course_service import authorized_course


class AttendanceReportService:
    def __init__(self, db, clock):
        self.db, self.clock = db, clock

    def student_history(self, student_id, course_id=None):
        params = [student_id, timestamp(self.clock)]
        course_filter = ''
        if course_id is not None:
            course_filter = ' AND s.course_id=?'
            params.append(course_id)
        query = (
            "SELECT s.id AS session_id,s.course_id,s.started_at,"
            "s.deadline_at,s.closed_at,c.course_code,c.name,c.semester,"
            "COALESCE(r.status,'absent') AS attendance_status,"
            "r.marked_at,r.marking_method "
            "FROM attendance_sessions s "
            "JOIN courses c ON c.id=s.course_id "
            "JOIN enrollments e ON e.course_id=s.course_id "
            "AND e.student_id=? AND e.enrolled_at<=s.started_at "
            "LEFT JOIN attendance_records r "
            "ON r.session_id=s.id AND r.student_id=e.student_id "
            "WHERE (s.status='closed' OR s.deadline_at<=?)"
            + course_filter
            + " ORDER BY s.started_at DESC,s.id DESC"
        )
        return self.db.execute(query, params).fetchall()

    def student_summary(self, student_id, course_id):
        rows = self.student_history(student_id, course_id)
        total = len(rows)
        attended = sum(row['attendance_status'] == 'present' for row in rows)
        return {
            'total': total,
            'attended': attended,
            'missed': total - attended,
            'percentage': round(
                attended / total * 100,
                1) if total else None}

    def course_report(self, actor, course_id):
        authorized_course(self.db, actor, course_id, staff_only=True)
        students = self.db.execute(
            'SELECT u.id,u.full_name,u.student_number,e.enrolled_at '
            'FROM enrollments e JOIN users u ON u.id=e.student_id '
            'WHERE e.course_id=? ORDER BY u.full_name',
            (course_id,
             )).fetchall()
        return [{**dict(student),
                 **self.student_summary(student['id'],
                                        course_id)} for student in students]
