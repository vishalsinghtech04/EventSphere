from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db
from models.event import Event, event_resources
from models.venue import Venue
from models.resource import Resource
from models.attendee import Attendee
from services.conflict_service import validate_event_creation
from services.resource_service import get_resource_utilization
from datetime import datetime

event_bp = Blueprint('event', __name__, url_prefix='/events')


@event_bp.route('/')
def list_events():
    """
    List events with filtering by status, event type, and date search.
    """
    query = Event.query

    status_filter = request.args.get('status', '').strip()
    type_filter = request.args.get('type', '').strip()
    search_query = request.args.get('search', '').strip()
    date_filter = request.args.get('date', '').strip()

    if status_filter:
        query = query.filter(Event.status == status_filter)
    
    if type_filter:
        query = query.filter(Event.event_type == type_filter)

    if search_query:
        query = query.filter(Event.name.ilike(f'%{search_query}%'))

    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(Event.event_date == filter_date)
        except ValueError:
            pass

    events = query.order_by(Event.event_date.asc(), Event.start_time.asc()).all()
    event_types = ['Conference', 'Seminar', 'Workshop', 'Technical Session', 'Cultural', 'Networking']
    statuses = ['Planning', 'Scheduled', 'Ongoing', 'Completed', 'Cancelled']

    return render_template(
        'events/list.html',
        events=events,
        event_types=event_types,
        statuses=statuses,
        current_status=status_filter,
        current_type=type_filter,
        current_search=search_query,
        current_date=date_filter
    )


@event_bp.route('/create', methods=['GET', 'POST'])
def create_event():
    """
    Multi-section Event Creation Wizard with conflict validation.
    """
    if request.method == 'POST':
        # Extract form inputs
        name = request.form.get('name', '').strip()
        event_type = request.form.get('event_type', 'Seminar')
        event_date = request.form.get('event_date', '')
        start_time = request.form.get('start_time', '')
        end_time = request.form.get('end_time', '')
        expected_participants = request.form.get('expected_participants', 1)
        budget = request.form.get('budget', 0.0)
        venue_id = request.form.get('venue_id')
        status = request.form.get('status', 'Scheduled')

        # Resource allocations: request.form keys like 'resource_1', 'resource_2'
        resources_allocated = {}
        all_resources = Resource.query.all()
        for res in all_resources:
            qty_val = request.form.get(f'resource_{res.id}', 0)
            try:
                qty_val = int(qty_val)
                if qty_val > 0:
                    resources_allocated[res.id] = qty_val
            except (ValueError, TypeError):
                pass

        payload = {
            'name': name,
            'event_type': event_type,
            'event_date': event_date,
            'start_time': start_time,
            'end_time': end_time,
            'expected_participants': expected_participants,
            'budget': budget,
            'venue_id': venue_id,
            'resources': resources_allocated
        }

        # Run strict validation & conflict detection engine
        is_valid, error_msg = validate_event_creation(payload)

        if not is_valid:
            flash(error_msg, 'danger')
            venues = Venue.query.all()
            resource_list = get_resource_utilization()
            return render_template(
                'events/create.html',
                venues=venues,
                resources=resource_list,
                form_data=request.form
            )

        # Parse date & time objects for DB save
        e_date = datetime.strptime(event_date, '%Y-%m-%d').date()
        s_time = datetime.strptime(start_time, '%H:%M').time() if len(start_time) == 5 else datetime.strptime(start_time, '%H:%M:%S').time()
        e_time = datetime.strptime(end_time, '%H:%M').time() if len(end_time) == 5 else datetime.strptime(end_time, '%H:%M:%S').time()

        new_event = Event(
            name=name,
            event_type=event_type,
            event_date=e_date,
            start_time=s_time,
            end_time=e_time,
            expected_participants=int(expected_participants),
            budget=float(budget),
            status=status,
            venue_id=int(venue_id) if venue_id else None
        )

        db.session.add(new_event)
        db.session.flush()  # get new_event.id

        # Insert allocated resources into association table
        for res_id, qty in resources_allocated.items():
            db.session.execute(
                event_resources.insert().values(
                    event_id=new_event.id,
                    resource_id=res_id,
                    quantity=qty
                )
            )

        db.session.commit()
        flash(f"Event '{name}' created successfully!", 'success')
        return redirect(url_for('event.detail_event', event_id=new_event.id))

    venues = Venue.query.all()
    resource_list = get_resource_utilization()
    return render_template('events/create.html', venues=venues, resources=resource_list, form_data={})


@event_bp.route('/<int:event_id>')
def detail_event(event_id):
    """
    Detailed Event View.
    """
    event = Event.query.get_or_404(event_id)
    
    # Query allocated resources with quantities
    allocated_rows = db.session.query(Resource, event_resources.c.quantity).join(
        event_resources, Resource.id == event_resources.c.resource_id
    ).filter(event_resources.c.event_id == event_id).all()

    resources_info = [
        {'resource': r[0], 'quantity': r[1]} for r in allocated_rows
    ]

    return render_template('events/detail.html', event=event, resources_info=resources_info)


@event_bp.route('/<int:event_id>/edit', methods=['GET', 'POST'])
def edit_event(event_id):
    """
    Edit existing event with conflict checks.
    """
    event = Event.query.get_or_404(event_id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        event_type = request.form.get('event_type', 'Seminar')
        event_date = request.form.get('event_date', '')
        start_time = request.form.get('start_time', '')
        end_time = request.form.get('end_time', '')
        expected_participants = request.form.get('expected_participants', 1)
        budget = request.form.get('budget', 0.0)
        venue_id = request.form.get('venue_id')
        status = request.form.get('status', 'Scheduled')

        resources_allocated = {}
        all_resources = Resource.query.all()
        for res in all_resources:
            qty_val = request.form.get(f'resource_{res.id}', 0)
            try:
                qty_val = int(qty_val)
                if qty_val > 0:
                    resources_allocated[res.id] = qty_val
            except (ValueError, TypeError):
                pass

        payload = {
            'name': name,
            'event_type': event_type,
            'event_date': event_date,
            'start_time': start_time,
            'end_time': end_time,
            'expected_participants': expected_participants,
            'budget': budget,
            'venue_id': venue_id,
            'resources': resources_allocated
        }

        is_valid, error_msg = validate_event_creation(payload, event_id=event_id)

        if not is_valid:
            flash(error_msg, 'danger')
            venues = Venue.query.all()
            resource_list = get_resource_utilization()

            # Temporarily update event object in memory with user input for form re-display
            if name: event.name = name
            if event_type: event.event_type = event_type
            if event_date:
                try: event.event_date = datetime.strptime(event_date, '%Y-%m-%d').date()
                except ValueError: pass
            if start_time:
                try: event.start_time = datetime.strptime(start_time, '%H:%M').time() if len(start_time) == 5 else datetime.strptime(start_time, '%H:%M:%S').time()
                except ValueError: pass
            if end_time:
                try: event.end_time = datetime.strptime(end_time, '%H:%M').time() if len(end_time) == 5 else datetime.strptime(end_time, '%H:%M:%S').time()
                except ValueError: pass
            if expected_participants:
                try: event.expected_participants = int(expected_participants)
                except (ValueError, TypeError): pass
            if budget:
                try: event.budget = float(budget)
                except (ValueError, TypeError): pass
            if venue_id:
                try: event.venue_id = int(venue_id)
                except (ValueError, TypeError): pass
            if status: event.status = status

            for res_item in resource_list:
                self_allocated = resources_allocated.get(res_item['id'], 0)
                res_item['available_quantity'] = min(res_item['total_quantity'], res_item['available_quantity'] + self_allocated)

            return render_template(
                'events/edit.html',
                event=event,
                venues=venues,
                resources=resource_list,
                current_allocations=resources_allocated
            )

        # Update event fields
        e_date = datetime.strptime(event_date, '%Y-%m-%d').date()
        s_time = datetime.strptime(start_time, '%H:%M').time() if len(start_time) == 5 else datetime.strptime(start_time, '%H:%M:%S').time()
        e_time = datetime.strptime(end_time, '%H:%M').time() if len(end_time) == 5 else datetime.strptime(end_time, '%H:%M:%S').time()

        event.name = name
        event.event_type = event_type
        event.event_date = e_date
        event.start_time = s_time
        event.end_time = e_time
        event.expected_participants = int(expected_participants)
        event.budget = float(budget)
        event.status = status
        event.venue_id = int(venue_id) if venue_id else None

        # Reset & update resource allocations
        db.session.execute(
            event_resources.delete().where(event_resources.c.event_id == event_id)
        )
        for res_id, qty in resources_allocated.items():
            db.session.execute(
                event_resources.insert().values(
                    event_id=event_id,
                    resource_id=res_id,
                    quantity=qty
                )
            )

        db.session.commit()
        flash(f"Event '{event.name}' updated successfully!", 'success')
        return redirect(url_for('event.detail_event', event_id=event.id))

    venues = Venue.query.all()
    resource_list = get_resource_utilization()
    
    # Get current allocations map {res_id: qty}
    current_allocations = {}
    rows = db.session.query(event_resources).filter(event_resources.c.event_id == event_id).all()
    for r in rows:
        current_allocations[r.resource_id] = r.quantity

    # Re-calculate available stock to include current event's own allocations when editing
    for res_item in resource_list:
        self_allocated = current_allocations.get(res_item['id'], 0)
        res_item['available_quantity'] = min(res_item['total_quantity'], res_item['available_quantity'] + self_allocated)

    return render_template(
        'events/edit.html',
        event=event,
        venues=venues,
        resources=resource_list,
        current_allocations=current_allocations
    )


@event_bp.route('/<int:event_id>/delete', methods=['POST'])
def delete_event(event_id):
    """
    Delete event and release resources.
    """
    event = Event.query.get_or_404(event_id)
    name = event.name
    db.session.delete(event)
    db.session.commit()
    flash(f"Event '{name}' deleted successfully.", 'info')
    return redirect(url_for('event.list_events'))
