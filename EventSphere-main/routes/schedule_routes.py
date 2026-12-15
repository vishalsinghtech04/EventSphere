from flask import Blueprint, render_template, request
from models.event import Event
from models.venue import Venue
from datetime import datetime, date

schedule_bp = Blueprint('schedule', __name__, url_prefix='/schedule')


@schedule_bp.route('/')
def index():
    """
    Schedule & Timeline view displaying chronologically sorted events with venue info and conflict warnings.
    """
    date_filter = request.args.get('date', '').strip()
    venue_filter = request.args.get('venue_id', '').strip()

    query = Event.query

    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(Event.event_date == filter_date)
        except ValueError:
            pass

    if venue_filter:
        try:
            query = query.filter(Event.venue_id == int(venue_filter))
        except (ValueError, TypeError):
            pass

    events = query.order_by(Event.event_date.asc(), Event.start_time.asc()).all()
    venues = Venue.query.all()

    # Detect conflicts among listed events for visual highlighting
    conflicts_set = set()
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            e1 = events[i]
            e2 = events[j]
            if (e1.status != 'Cancelled' and e2.status != 'Cancelled' and
                e1.venue_id and e1.venue_id == e2.venue_id and
                e1.event_date == e2.event_date):
                # Overlap check
                if max(e1.start_time, e2.start_time) < min(e1.end_time, e2.end_time):
                    conflicts_set.add(e1.id)
                    conflicts_set.add(e2.id)

    return render_template(
        'schedule/index.html',
        events=events,
        venues=venues,
        conflicts=conflicts_set,
        current_date=date_filter,
        current_venue=venue_filter
    )
