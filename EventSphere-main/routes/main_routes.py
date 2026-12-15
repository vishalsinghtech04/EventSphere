from flask import Blueprint, render_template
from services.report_service import get_dashboard_stats
from models.event import Event
from models.venue import Venue
from services.resource_service import get_resource_utilization
from datetime import date

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def landing():
    """
    Public SaaS landing page.
    """
    return render_template('landing.html')


@main_bp.route('/dashboard')
def dashboard():
    """
    Overview Dashboard with KPI Cards, Upcoming Events, Venue & Resource Availability.
    """
    from models.attendee import Attendee
    from models.vendor import VendorAssignment

    stats = get_dashboard_stats()
    today = date.today()
    
    # Upcoming & Recent Events
    upcoming_events = Event.query.filter(
        Event.event_date >= today,
        Event.status.in_(['Scheduled', 'Planning'])
    ).order_by(Event.event_date.asc(), Event.start_time.asc()).limit(5).all()

    recent_events = Event.query.order_by(Event.created_at.desc()).limit(5).all()
    recent_registrations = Attendee.query.order_by(Attendee.registered_at.desc()).limit(5).all()
    recent_vendor_assignments = VendorAssignment.query.order_by(VendorAssignment.created_at.desc()).limit(5).all()

    venues = Venue.query.all()
    resource_utilization = get_resource_utilization()

    return render_template(
        'dashboard.html',
        stats=stats,
        upcoming_events=upcoming_events,
        recent_events=recent_events,
        recent_registrations=recent_registrations,
        recent_vendor_assignments=recent_vendor_assignments,
        venues=venues,
        resources=resource_utilization
    )
