from datetime import datetime, time
from models import db
from models.venue import Venue
from models.resource import Resource
from models.event import Event, event_resources


def validate_event_creation(data, event_id=None):
    """
    Comprehensive validation & conflict detection engine.
    Returns (is_valid: bool, error_message: str or None)
    """
    # 1. Required fields presence
    name = data.get('name', '').strip()
    event_type = data.get('event_type', 'Seminar').strip()
    date_str = data.get('event_date', '').strip()
    start_str = data.get('start_time', '').strip()
    end_str = data.get('end_time', '').strip()
    venue_id = data.get('venue_id')
    expected_participants = data.get('expected_participants', 0)
    budget = data.get('budget', 0.0)
    allocated_resources = data.get('resources', {})  # dict of {resource_id: quantity}

    if not name:
        return False, "Event name cannot be empty."
    
    if not date_str or not start_str or not end_str:
        return False, "Event date, start time, and end time are required."

    # Parse date and time
    try:
        event_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return False, "Invalid event date format. Expected YYYY-MM-DD."

    try:
        start_t = datetime.strptime(start_str, '%H:%M').time() if len(start_str) == 5 else datetime.strptime(start_str, '%H:%M:%S').time()
        end_t = datetime.strptime(end_str, '%H:%M').time() if len(end_str) == 5 else datetime.strptime(end_str, '%H:%M:%S').time()
    except ValueError:
        return False, "Invalid start or end time format. Expected HH:MM."

    if end_t <= start_t:
        return False, "End time must be after start time."

    try:
        expected_participants = int(expected_participants)
        if expected_participants <= 0:
            return False, "Expected participants must be a positive integer."
    except (ValueError, TypeError):
        return False, "Invalid expected participants value."

    try:
        budget = float(budget)
        if budget < 0:
            return False, "Budget cannot be negative."
    except (ValueError, TypeError):
        return False, "Invalid budget value."

    # 2. Venue validation & capacity check
    if venue_id:
        try:
            venue_id = int(venue_id)
        except (ValueError, TypeError):
            return False, "Invalid venue selection."

        venue = db.session.get(Venue, venue_id)
        if not venue:
            return False, "Selected venue does not exist."

        if venue.status != 'Available':
            return False, f"Venue '{venue.name}' is currently unavailable ({venue.status})."

        if expected_participants > venue.capacity:
            return False, f"Capacity Conflict: Expected participants ({expected_participants}) exceeds venue capacity ({venue.capacity}) for '{venue.name}'."

        # 3. Double booking check (Venue overlap)
        overlapping_events = Event.query.filter(
            Event.venue_id == venue_id,
            Event.event_date == event_date,
            Event.status != 'Cancelled'
        )

        if event_id:
            overlapping_events = overlapping_events.filter(Event.id != event_id)

        for existing_event in overlapping_events.all():
            # Overlap condition: max(start1, start2) < min(end1, end2)
            if max(start_t, existing_event.start_time) < min(end_t, existing_event.end_time):
                start_fmt = existing_event.start_time.strftime('%I:%M %p')
                end_fmt = existing_event.end_time.strftime('%I:%M %p')
                return False, f"Scheduling Conflict: {venue.name} is already booked from {start_fmt} to {end_fmt} for '{existing_event.name}'."

    # 4. Resource availability & capacity check
    if allocated_resources:
        # Find all active events on the same date overlapping in time
        overlapping_event_ids = [
            e.id for e in Event.query.filter(
                Event.event_date == event_date,
                Event.status != 'Cancelled'
            ).all()
            if max(start_t, e.start_time) < min(end_t, e.end_time) and e.id != event_id
        ]

        for res_id_raw, qty_requested_raw in allocated_resources.items():
            try:
                res_id = int(res_id_raw)
                qty_req = int(qty_requested_raw)
            except (ValueError, TypeError):
                continue

            if qty_req <= 0:
                continue

            resource = db.session.get(Resource, res_id)
            if not resource:
                return False, f"Requested resource ID {res_id} does not exist."

            if resource.status == 'Unavailable':
                return False, f"Resource '{resource.name}' is currently marked as Unavailable."

            # Calculate total currently allocated to overlapping events
            allocated_in_overlap = 0
            if overlapping_event_ids:
                rows = db.session.query(event_resources).filter(
                    event_resources.c.event_id.in_(overlapping_event_ids),
                    event_resources.c.resource_id == res_id
                ).all()
                allocated_in_overlap = sum(r.quantity for r in rows)

            available_now = resource.total_quantity - allocated_in_overlap

            if qty_req > available_now:
                return False, f"Resource Conflict: Only {available_now} unit(s) of '{resource.name}' are available for the selected time window ({allocated_in_overlap} allocated to overlapping events)."

    return True, None
