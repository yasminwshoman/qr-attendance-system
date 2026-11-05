from flask import Blueprint, g, render_template
from database import get_db
from security import roles_required
from services.course_service import list_courses

bp = Blueprint('student', __name__, url_prefix='/student')


@bp.get('/')
@roles_required('student')
def dashboard():
    return render_template('dashboard.html',courses=list_courses(get_db(),g.user))
