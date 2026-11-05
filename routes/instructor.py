from flask import Blueprint, g, render_template
from database import get_db
from security import roles_required
from services.course_service import list_courses

bp = Blueprint('instructor', __name__, url_prefix='/instructor')


@bp.get('/')
@roles_required('instructor')
def dashboard():
    return render_template('dashboard.html',courses=list_courses(get_db(),g.user))
