from flask import Blueprint, flash, g, jsonify, render_template, request
from database import get_db
from security import roles_required
from services.course_service import list_courses
from routes.helpers import attendance_service
from services.errors import RuleError

bp = Blueprint('student', __name__, url_prefix='/student')


@bp.get('/')
@roles_required('student')
def dashboard():
    return render_template('dashboard.html',courses=list_courses(get_db(),g.user))


@bp.route('/scan',methods=['GET','POST'])
@roles_required('student')
def scan():
    if request.method=='POST':
        payload = request.get_json(silent=True) if request.is_json else request.form
        token = (payload or {}).get('token','') if isinstance(payload,dict) or not request.is_json else ''
        try:
            attendance_service().check_in(g.user,token.strip() if isinstance(token,str) else token)
            message, status = 'Attendance marked successfully.', 200
        except RuleError as error:
            message, status = str(error), 409
        if request.is_json:
            return jsonify(ok=status==200,message=message),status
        flash(message,'success' if status==200 else 'danger')
        return render_template('scan_qr.html'),status
    return render_template('scan_qr.html')
