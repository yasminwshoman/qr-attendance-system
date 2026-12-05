from flask import abort, current_app
from database import get_db
from routes.courses import permitted_course
from services.attendance_service import AttendanceService
from services.qr_service import QRTokenService
from services.errors import RuleError


def attendance_service():
    clock = current_app.extensions['clock']
    return AttendanceService(
        get_db(), clock, QRTokenService(
            current_app.config['SECRET_KEY'], clock))


def permitted_session(sid):
    try:
        attendance = attendance_service().get_session(sid)
    except RuleError:
        abort(404)
    permitted_course(attendance['course_id'], staff_only=True)
    return attendance
