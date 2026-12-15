from flask import Blueprint, render_template, abort
from models.ticket import Ticket
from models.attendee import Attendee
from models.event import Event
from services.ticket_service import get_ticket_by_id

ticket_bp = Blueprint('ticket', __name__, url_prefix='/tickets')


@ticket_bp.route('/<ticket_id>')
def view_ticket(ticket_id):
    """
    Renders styled digital ticket page for a given ticket ID.
    """
    ticket = get_ticket_by_id(ticket_id)
    if not ticket:
        abort(404)

    attendee = Attendee.query.filter_by(registration_id=ticket.registration_id).first_or_404()
    event = Event.query.get_or_404(ticket.event_id)

    return render_template(
        'tickets/view.html',
        ticket=ticket,
        attendee=attendee,
        event=event
    )
