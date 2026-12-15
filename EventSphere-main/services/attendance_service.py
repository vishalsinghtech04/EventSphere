import json
from models import db
from models.ticket import Ticket
from models.attendee import Attendee
from models.event import Event


def verify_and_checkin(ticket_query_or_payload):
    """
    Verifies a ticket ID or JSON QR payload and processes participant check-in.
    Returns (success: bool, message: str, attendee_object or None)
    """
    if not ticket_query_or_payload:
        return False, "This ticket could not be verified.", None

    ticket_query_or_payload = ticket_query_or_payload.strip()
    ticket_id = None

    # Try parsing JSON payload if scanned via QR
    if ticket_query_or_payload.startswith('{') and ticket_query_or_payload.endswith('}'):
        try:
            payload_data = json.loads(ticket_query_or_payload)
            ticket_id = payload_data.get('ticket_id')
        except json.JSONDecodeError:
            pass

    if not ticket_id:
        ticket_id = ticket_query_or_payload.upper()

    # Find Ticket record
    ticket = Ticket.query.filter(db.func.upper(Ticket.ticket_id) == ticket_id.upper()).first()

    if not ticket:
        return False, "This ticket could not be verified.", None

    # Find associated Attendee
    attendee = Attendee.query.filter_by(registration_id=ticket.registration_id).first()
    if not attendee:
        return False, "This ticket could not be verified.", None

    if attendee.attendance_status == 'Checked In':
        return False, "Participant already checked in.", attendee

    if attendee.attendance_status == 'Cancelled':
        return False, "This registration has been cancelled.", attendee

    # Update status to Checked In
    attendee.attendance_status = 'Checked In'
    db.session.commit()

    return True, f"Check-in successful! Welcome, {attendee.name}.", attendee


def get_attendance_stats(event_id=None):
    """
    Calculates total registered, checked in, and absent stats across all events or for a specific event.
    """
    query = Attendee.query
    if event_id:
        query = query.filter(Attendee.event_id == event_id)

    total_registered = query.count()
    checked_in = query.filter(Attendee.attendance_status == 'Checked In').count()
    absent = query.filter(Attendee.attendance_status == 'Absent').count()
    cancelled = query.filter(Attendee.attendance_status == 'Cancelled').count()
    registered_pending = query.filter(Attendee.attendance_status == 'Registered').count()

    return {
        'total_registered': total_registered,
        'checked_in': checked_in,
        'absent': absent,
        'pending': registered_pending,
        'cancelled': cancelled
    }
