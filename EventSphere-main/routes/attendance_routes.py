from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db
from models.attendee import Attendee
from models.event import Event
from services.attendance_service import verify_and_checkin, get_attendance_stats

attendance_bp = Blueprint('attendance', __name__, url_prefix='/attendance')


@attendance_bp.route('/')
def index():
    """
    Organizer Attendance Dashboard with filter by event, search, and KPI metrics.
    """
    event_filter = request.args.get('event_id', '').strip()
    search_query = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Attendee.query

    selected_event_id = None
    if event_filter:
        try:
            selected_event_id = int(event_filter)
            query = query.filter(Attendee.event_id == selected_event_id)
        except (ValueError, TypeError):
            pass

    if status_filter:
        query = query.filter(Attendee.attendance_status == status_filter)

    if search_query:
        query = query.filter(
            (Attendee.name.ilike(f'%{search_query}%')) |
            (Attendee.email.ilike(f'%{search_query}%')) |
            (Attendee.ticket_id.ilike(f'%{search_query}%'))
        )

    attendees = query.order_by(Attendee.name.asc()).all()
    events = Event.query.all()
    stats = get_attendance_stats(event_id=selected_event_id)

    return render_template(
        'attendance/index.html',
        attendees=attendees,
        events=events,
        stats=stats,
        current_event=event_filter,
        current_status=status_filter,
        current_search=search_query
    )


@attendance_bp.route('/checkin', methods=['GET'])
def checkin_page():
    """
    Check-in page for event organizers (supports manual entry & camera QR scanning).
    """
    events = Event.query.filter(Event.status.in_(['Scheduled', 'Ongoing'])).all()
    return render_template('attendance/checkin.html', events=events)


@attendance_bp.route('/verify', methods=['POST'])
def verify_ticket_endpoint():
    """
    Processes ticket ID or QR payload submission for participant check-in.
    Supports both standard form submission and AJAX fetch requests.
    """
    ticket_payload = request.form.get('ticket_payload') or ''
    if request.is_json:
        data = request.get_json() or {}
        ticket_payload = data.get('ticket_payload', '')

    success, message, attendee = verify_and_checkin(ticket_payload)

    if request.is_json:
        return jsonify({
            'success': success,
            'message': message,
            'attendee': attendee.to_dict() if attendee else None
        }), 200 if success else 400

    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')

    return redirect(url_for('attendance.checkin_page'))
