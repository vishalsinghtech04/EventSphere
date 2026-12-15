from models import db
from models.ticket import Ticket
from models.attendee import Attendee
from models.event import Event
from services.qr_service import generate_qr_code


def generate_next_ticket_id():
    """
    Generates unique ticket ID formatted as TKT1001, TKT1002, etc.
    """
    last_ticket = Ticket.query.order_by(Ticket.id.desc()).first()
    if not last_ticket:
        return 'TKT1001'
    try:
        num = int(last_ticket.ticket_id.replace('TKT', ''))
        return f'TKT{num + 1}'
    except ValueError:
        return f'TKT{last_ticket.id + 1001}'


def create_ticket_for_attendee(attendee, event):
    """
    Generates a unique Ticket record with QR code for the given attendee.
    """
    ticket_id = generate_next_ticket_id()
    
    # Generate QR Code image & JSON payload
    qr_code_path, qr_payload = generate_qr_code(
        ticket_id=ticket_id,
        registration_id=attendee.registration_id,
        event_id=event.id
    )

    ticket = Ticket(
        ticket_id=ticket_id,
        event_id=event.id,
        registration_id=attendee.registration_id,
        qr_code=qr_code_path,
        qr_payload=qr_payload
    )

    db.session.add(ticket)
    db.session.flush()

    # Link ticket_id on attendee model
    attendee.ticket_id = ticket_id
    db.session.commit()

    return ticket


def get_ticket_by_id(ticket_id):
    """
    Fetches ticket by unique string ticket_id (case insensitive).
    """
    if not ticket_id:
        return None
    return Ticket.query.filter(db.func.upper(Ticket.ticket_id) == ticket_id.strip().upper()).first()
