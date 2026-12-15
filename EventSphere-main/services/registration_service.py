import re
from models import db
from models.attendee import Attendee
from models.event import Event
from services.ticket_service import create_ticket_for_attendee
from services.notification_service import create_notification


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_indian_phone(phone):
    # Remove spaces, hyphens, and leading +91 / 0
    cleaned = re.sub(r'[\s\-\(\)]', '', phone)
    if cleaned.startswith('+91'):
        cleaned = cleaned[3:]
    elif cleaned.startswith('91') and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith('0') and len(cleaned) == 11:
        cleaned = cleaned[1:]
    
    # Must be exactly 10 digits starting with 6-9
    pattern = r'^[6-9]\d{9}$'
    return bool(re.match(pattern, cleaned)), cleaned


def generate_next_registration_id():
    """
    Generates unique registration ID formatted as REG1001, REG1002, etc.
    """
    last_reg = Attendee.query.order_by(Attendee.id.desc()).first()
    if not last_reg:
        return 'REG1001'
    try:
        num = int(last_reg.registration_id.replace('REG', ''))
        return f'REG{num + 1}'
    except ValueError:
        return f'REG{last_reg.id + 1001}'


def register_participant(data):
    """
    Validates form data, checks duplicate registration, creates Attendee record,
    generates Digital Ticket & QR code, and triggers Notification.
    Returns (success: bool, result_or_error_message)
    """
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    phone_raw = data.get('phone', '').strip()
    college = data.get('college', '').strip()
    department = data.get('department', '').strip()
    event_id_raw = data.get('event_id')

    if not name:
        return False, "Student Name is required."
    
    if not email or not validate_email(email):
        return False, "Please provide a valid email address."

    is_phone_valid, formatted_phone = validate_indian_phone(phone_raw)
    if not phone_raw or not is_phone_valid:
        return False, "Please provide a valid 10-digit Indian phone number (e.g. 9876543210)."

    if not college:
        return False, "College Name is required."

    if not department:
        return False, "Department is required."

    try:
        event_id = int(event_id_raw)
    except (ValueError, TypeError):
        return False, "Please select a valid event."

    event = db.session.get(Event, event_id)
    if not event:
        return False, "The selected event does not exist."

    # Duplicate Registration Check (event_id + email OR event_id + phone)
    existing_email = Attendee.query.filter(
        Attendee.event_id == event_id,
        db.func.lower(Attendee.email) == email
    ).first()

    if existing_email:
        return False, "This participant is already registered for this event."

    existing_phone = Attendee.query.filter(
        Attendee.event_id == event_id,
        Attendee.phone == formatted_phone
    ).first()

    if existing_phone:
        return False, "This participant is already registered for this event."

    # Create Attendee record
    registration_id = generate_next_registration_id()
    attendee = Attendee(
        registration_id=registration_id,
        name=name,
        email=email,
        phone=formatted_phone,
        college=college,
        department=department,
        attendance_status='Registered',
        event_id=event_id
    )

    db.session.add(attendee)
    db.session.flush()

    # Generate Ticket & QR Code
    ticket = create_ticket_for_attendee(attendee, event)

    # Create confirmation notification
    create_notification(
        recipient_type='Participant',
        recipient_id=attendee.email,
        event_id=event.id,
        message=f"Your registration for '{event.name}' is confirmed. Ticket ID: {ticket.ticket_id}",
        notification_type='Registration Confirmation'
    )

    return True, attendee
