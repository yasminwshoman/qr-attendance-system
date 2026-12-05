from behave import given, when, then

from models import User
from services.course_service import enroll
from services.errors import RuleError


@given('a controllable attendance session with an enrolled student')
def given_enrolled_session(context):
    enroll(
        context.db,
        context.admin,
        context.clock,
        context.course_id,
        context.student_id,
    )
    context.session_id = context.attendance.start_session(
        context.instructor,
        context.course_id,
    )
    context.result = None
    context.error = None


@given('a controllable attendance session with an unenrolled student')
def given_unenrolled_session(context):
    context.session_id = context.attendance.start_session(
        context.instructor,
        context.course_id,
    )
    context.result = None
    context.error = None


@given('a QR token issued at session start')
def given_qr_token(context):
    session = context.attendance.get_session(context.session_id)
    context.token = context.tokens.issue(session)


@when('the enrolled student submits a valid QR token')
def submit_enrolled_token(context):
    session = context.attendance.get_session(context.session_id)
    try:
        token = context.tokens.issue(session)
        context.result = context.attendance.check_in(context.student, token)
        context.error = None
    except RuleError as error:
        context.error = str(error)


@when('the enrolled student submits a valid QR token again')
def submit_enrolled_token_again(context):
    submit_enrolled_token(context)


@when('the unenrolled student submits a valid QR token')
def submit_unenrolled_token(context):
    student_id = context.db.execute(
        'INSERT INTO users(full_name,email,student_number,password_hash,role,created_at) '
        'VALUES(?,?,?,?,?,?)',
        ('Unenrolled Student',
         'unenrolled@gherkin.test',
         'G2',
         'not-used',
         'student',
         1),
    ).lastrowid
    context.unenrolled = User.from_row(
        context.db.execute('SELECT * FROM users WHERE id=?', (student_id,)).fetchone()
    )
    session = context.attendance.get_session(context.session_id)
    token = context.tokens.issue(session)
    try:
        context.attendance.check_in(context.unenrolled, token)
        context.error = None
    except RuleError as error:
        context.error = str(error)


@when('the clock advances {seconds:d} seconds')
def advance_clock(context, seconds):
    context.clock.advance(seconds)


@when('the clock advances {seconds:d} second')
def advance_one_second(context, seconds):
    context.clock.advance(seconds)


@when('the token is validated')
def validate_token(context):
    session = context.attendance.get_session(context.session_id)
    try:
        context.tokens.validate(context.token, session)
        context.error = None
    except RuleError as error:
        context.error = str(error)


@when('the administrator marks the student present with a valid reason')
def administer_correction(context):
    context.attendance.correct(
        context.admin,
        context.session_id,
        context.student_id,
        'present',
        'Verified on the paper register',
    )


@then('the student is marked present')
def then_present(context):
    record = context.db.execute(
        'SELECT status FROM attendance_records WHERE session_id=? AND student_id=?',
        (context.session_id, context.student_id),
    ).fetchone()
    assert context.error is None
    assert record is not None
    assert record['status'] == 'present'


@then('the token is accepted')
def then_token_accepted(context):
    assert context.error is None


@then('the QR token is rejected as expired')
def then_token_expired(context):
    assert context.error == 'QR code expired.'


@then('the attendance window is rejected')
def then_window_rejected(context):
    assert context.error == 'Attendance window ended.'


@then('the duplicate check-in is rejected')
def then_duplicate_rejected(context):
    assert context.error == 'Already marked present.'


@then('the unenrolled student is rejected')
def then_unenrolled_rejected(context):
    assert context.error == 'Student not enrolled in this course.'


@then('a correction audit entry is created')
def then_audit_created(context):
    audit = context.attendance.correction_history(context.session_id)
    assert len(audit) == 1
    assert audit[0]['previous_status'] == 'absent'
    assert audit[0]['new_status'] == 'present'
