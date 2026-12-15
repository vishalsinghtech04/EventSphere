from models import db
from models.event import Event, event_resources
from models.venue import Venue
from models.resource import Resource
from models.attendee import Attendee
from services.resource_service import get_resource_utilization
from datetime import datetime, date


def get_dashboard_stats():
    """
    Computes top KPI stats for the Dashboard & Reports modules.
    """
    from models.vendor import Vendor

    total_events = Event.query.count()
    today = date.today()
    
    upcoming_events = Event.query.filter(
        Event.event_date >= today,
        Event.status.in_(['Scheduled', 'Planning'])
    ).count()

    completed_events = Event.query.filter(Event.status == 'Completed').count()
    available_venues = Venue.query.filter(Venue.status == 'Available').count()
    
    resources_data = get_resource_utilization()
    available_resources_count = sum(r['available_quantity'] for r in resources_data)
    total_resources_count = sum(r['total_quantity'] for r in resources_data)

    total_participants = db.session.query(db.func.sum(Event.expected_participants)).scalar() or 0
    total_budget = db.session.query(db.func.sum(Event.budget)).scalar() or 0.0

    total_registrations = Attendee.query.count()
    checked_in_participants = Attendee.query.filter(Attendee.attendance_status == 'Checked In').count()
    total_vendors = Vendor.query.count()

    return {
        'total_events': total_events,
        'upcoming_events': upcoming_events,
        'completed_events': completed_events,
        'available_venues': available_venues,
        'total_venues': Venue.query.count(),
        'available_resources_count': available_resources_count,
        'total_resources_count': total_resources_count,
        'total_participants': total_participants,
        'total_budget': total_budget,
        'total_registrations': total_registrations,
        'checked_in_participants': checked_in_participants,
        'total_vendors': total_vendors
    }


def get_reports_data():
    """
    Generates detailed report analytics: status breakdown, venue usage, resource usage, budget summary.
    """
    stats = get_dashboard_stats()
    
    # Status Breakdown
    statuses = ['Planning', 'Scheduled', 'Ongoing', 'Completed', 'Cancelled']
    status_counts = {}
    for s in statuses:
        status_counts[s] = Event.query.filter(Event.status == s).count()

    # Venue Utilization
    venues = Venue.query.all()
    venue_reports = []
    for v in venues:
        event_count = Event.query.filter(Event.venue_id == v.id).count()
        scheduled_count = Event.query.filter(Event.venue_id == v.id, Event.status == 'Scheduled').count()
        venue_reports.append({
            'name': v.name,
            'capacity': v.capacity,
            'location': v.location,
            'total_events': event_count,
            'scheduled_events': scheduled_count,
            'status': v.status
        })

    # Resource Utilization
    resource_reports = get_resource_utilization()

    # Events breakdown by Type
    type_rows = db.session.query(
        Event.event_type, db.func.count(Event.id), db.func.sum(Event.budget)
    ).group_by(Event.event_type).all()

    type_summary = [
        {'type': r[0], 'count': r[1], 'total_budget': r[2] or 0.0}
        for r in type_rows
    ]

    return {
        'stats': stats,
        'status_counts': status_counts,
        'venue_reports': venue_reports,
        'resource_reports': resource_reports,
        'type_summary': type_summary
    }
