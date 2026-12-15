from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db
from models.venue import Venue
from models.event import Event
from datetime import datetime

venue_bp = Blueprint('venue', __name__, url_prefix='/venues')


@venue_bp.route('/')
def list_venues():
    """
    List venues with search capability and card-based layout.
    """
    search_query = request.args.get('search', '').strip()
    query = Venue.query

    if search_query:
        query = query.filter(
            (Venue.name.ilike(f'%{search_query}%')) |
            (Venue.location.ilike(f'%{search_query}%'))
        )

    venues = query.order_by(Venue.name.asc()).all()

    # Calculate active bookings for each venue
    venue_data = []
    for v in venues:
        active_bookings = Event.query.filter(
            Event.venue_id == v.id,
            Event.status.in_(['Scheduled', 'Ongoing'])
        ).count()

        venue_data.append({
            'venue': v,
            'active_bookings': active_bookings
        })

    return render_template('venues/list.html', venue_data=venue_data, current_search=search_query)


@venue_bp.route('/add', methods=['POST'])
def add_venue():
    """
    Add a new venue.
    """
    name = request.form.get('name', '').strip()
    capacity = request.form.get('capacity', 0)
    location = request.form.get('location', '').strip()
    status = request.form.get('status', 'Available')

    if not name or not location:
        flash("Venue name and location are required.", 'danger')
        return redirect(url_for('venue.list_venues'))

    try:
        capacity = int(capacity)
        if capacity <= 0:
            flash("Capacity must be a positive integer.", 'danger')
            return redirect(url_for('venue.list_venues'))
    except (ValueError, TypeError):
        flash("Invalid capacity value.", 'danger')
        return redirect(url_for('venue.list_venues'))

    # Check for duplicate venue name (case-insensitive)
    existing = Venue.query.filter(db.func.lower(Venue.name) == name.lower()).first()
    if existing:
        flash(f"A venue named '{name}' already exists.", 'danger')
        return redirect(url_for('venue.list_venues'))

    venue = Venue(name=name, capacity=capacity, location=location, status=status)
    db.session.add(venue)
    db.session.commit()

    flash(f"Venue '{name}' added successfully!", 'success')
    return redirect(url_for('venue.list_venues'))


@venue_bp.route('/<int:venue_id>/edit', methods=['POST'])
def edit_venue(venue_id):
    """
    Edit venue details.
    """
    venue = Venue.query.get_or_404(venue_id)
    name = request.form.get('name', '').strip()
    capacity = request.form.get('capacity', 0)
    location = request.form.get('location', '').strip()
    status = request.form.get('status', 'Available')

    if not name or not location:
        flash("Venue name and location are required.", 'danger')
        return redirect(url_for('venue.list_venues'))

    try:
        capacity = int(capacity)
        if capacity <= 0:
            flash("Capacity must be a positive integer.", 'danger')
            return redirect(url_for('venue.list_venues'))
    except (ValueError, TypeError):
        flash("Invalid capacity value.", 'danger')
        return redirect(url_for('venue.list_venues'))

    # Check duplicate name if changed (case-insensitive)
    if name.lower() != venue.name.lower() and Venue.query.filter(db.func.lower(Venue.name) == name.lower()).first():
        flash(f"A venue named '{name}' already exists.", 'danger')
        return redirect(url_for('venue.list_venues'))

    venue.name = name
    venue.capacity = capacity
    venue.location = location
    venue.status = status

    db.session.commit()
    flash(f"Venue '{venue.name}' updated successfully!", 'success')
    return redirect(url_for('venue.list_venues'))


@venue_bp.route('/<int:venue_id>/delete', methods=['POST'])
def delete_venue(venue_id):
    """
    Delete venue.
    """
    venue = Venue.query.get_or_404(venue_id)
    name = venue.name
    
    # Check if there are active events booked in this venue
    active_events = Event.query.filter(
        Event.venue_id == venue_id,
        Event.status.in_(['Scheduled', 'Ongoing', 'Planning'])
    ).count()

    if active_events > 0:
        flash(f"Cannot delete venue '{name}' because it has {active_events} active/scheduled event(s).", 'danger')
        return redirect(url_for('venue.list_venues'))

    db.session.delete(venue)
    db.session.commit()
    flash(f"Venue '{name}' deleted successfully.", 'info')
    return redirect(url_for('venue.list_venues'))


@venue_bp.route('/check-suitability', methods=['POST'])
def check_suitability():
    """
    AJAX helper endpoint: checks suitability & availability of all venues for a date, time range, and participant count.
    """
    data = request.get_json() or {}
    date_str = data.get('event_date')
    start_str = data.get('start_time')
    end_str = data.get('end_time')
    participants = int(data.get('expected_participants', 0))
    current_event_id = data.get('event_id')

    if not date_str or not start_str or not end_str:
        return jsonify({'error': 'Missing required date/time parameters'}), 400

    try:
        e_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        s_time = datetime.strptime(start_str, '%H:%M').time() if len(start_str) == 5 else datetime.strptime(start_str, '%H:%M:%S').time()
        e_time = datetime.strptime(end_str, '%H:%M').time() if len(end_str) == 5 else datetime.strptime(end_str, '%H:%M:%S').time()
    except ValueError:
        return jsonify({'error': 'Invalid date/time format'}), 400

    venues = Venue.query.all()
    results = []

    for v in venues:
        suitable = True
        reason = "Available"

        if v.status != 'Available':
            suitable = False
            reason = f"Venue is {v.status}"
        elif participants > v.capacity:
            suitable = False
            reason = f"Insufficient capacity ({v.capacity} < {participants})"
        else:
            # Overlap check
            query = Event.query.filter(
                Event.venue_id == v.id,
                Event.event_date == e_date,
                Event.status != 'Cancelled'
            )
            if current_event_id:
                query = query.filter(Event.id != current_event_id)

            overlapping = [
                e for e in query.all()
                if max(s_time, e.start_time) < min(e_time, e.end_time)
            ]

            if overlapping:
                suitable = False
                reason = f"Booked by '{overlapping[0].name}' ({overlapping[0].start_time.strftime('%H:%M')}-{overlapping[0].end_time.strftime('%H:%M')})"

        results.append({
            'id': v.id,
            'name': v.name,
            'capacity': v.capacity,
            'location': v.location,
            'suitable': suitable,
            'reason': reason
        })

    return jsonify({'venues': results})
