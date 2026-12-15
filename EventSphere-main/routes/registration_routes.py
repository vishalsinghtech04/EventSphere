from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db
from models.attendee import Attendee
from models.event import Event
from services.registration_service import register_participant

registration_bp = Blueprint('registration', __name__, url_prefix='/registrations')


@registration_bp.route('/')
def list_registrations():
    """
    Organizer view listing all participant registrations with filters and search.
    """
    event_filter = request.args.get('event_id', '').strip()
    status_filter = request.args.get('status', '').strip()
    search_query = request.args.get('search', '').strip()

    query = Attendee.query

    if event_filter:
        try:
            query = query.filter(Attendee.event_id == int(event_filter))
        except (ValueError, TypeError):
            pass

    if status_filter:
        query = query.filter(Attendee.attendance_status == status_filter)

    if search_query:
        query = query.filter(
            (Attendee.name.ilike(f'%{search_query}%')) |
            (Attendee.email.ilike(f'%{search_query}%')) |
            (Attendee.registration_id.ilike(f'%{search_query}%')) |
            (Attendee.college.ilike(f'%{search_query}%'))
        )

    registrations = query.order_by(Attendee.registered_at.desc()).all()
    events = Event.query.all()
    statuses = ['Registered', 'Checked In', 'Absent', 'Cancelled']

    return render_template(
        'registrations/list.html',
        registrations=registrations,
        events=events,
        statuses=statuses,
        current_event=event_filter,
        current_status=status_filter,
        current_search=search_query
    )


@registration_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    Participant Registration Form page.
    """
    if request.method == 'POST':
        form_data = request.form
        success, result = register_participant(form_data)

        if not success:
            flash(result, 'danger')
            events = Event.query.filter(Event.status.in_(['Scheduled', 'Planning'])).all()
            return render_template('registrations/register.html', events=events, form_data=form_data)

        attendee = result
        flash(f"Registration successful! Welcome {attendee.name}. Ticket generated: {attendee.ticket_id}", 'success')
        return redirect(url_for('ticket.view_ticket', ticket_id=attendee.ticket_id))

    selected_event_id = request.args.get('event_id', '')
    events = Event.query.filter(Event.status.in_(['Scheduled', 'Planning'])).all()
    return render_template('registrations/register.html', events=events, selected_event_id=selected_event_id, form_data={})


@registration_bp.route('/<int:attendee_id>/status', methods=['POST'])
def update_status(attendee_id):
    """
    Update participant attendance status manually.
    """
    attendee = Attendee.query.get_or_404(attendee_id)
    new_status = request.form.get('status')
    if new_status in ['Registered', 'Checked In', 'Absent', 'Cancelled']:
        attendee.attendance_status = new_status
        db.session.commit()
        flash(f"Status for {attendee.name} updated to '{new_status}'.", 'success')
    else:
        flash("Invalid status.", 'danger')
    return redirect(request.referrer or url_for('registration.list_registrations'))


@registration_bp.route('/<int:attendee_id>/delete', methods=['POST'])
def delete_registration(attendee_id):
    """
    Cancel/Delete registration record.
    """
    attendee = Attendee.query.get_or_404(attendee_id)
    name = attendee.name
    db.session.delete(attendee)
    db.session.commit()
    flash(f"Registration for '{name}' deleted.", 'info')
    return redirect(url_for('registration.list_registrations'))
