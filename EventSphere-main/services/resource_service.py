from models import db
from models.resource import Resource
from models.event import Event, event_resources
from datetime import datetime


def get_resource_utilization():
    """
    Returns a list of resources with computed allocated quantity across active events.
    """
    resources = Resource.query.all()
    result = []
    
    # Active event ids (Scheduled or Ongoing)
    active_events = Event.query.filter(Event.status.in_(['Scheduled', 'Ongoing'])).all()
    active_event_ids = [e.id for e in active_events]

    for res in resources:
        allocated = 0
        if active_event_ids:
            rows = db.session.query(event_resources).filter(
                event_resources.c.event_id.in_(active_event_ids),
                event_resources.c.resource_id == res.id
            ).all()
            allocated = sum(r.quantity for r in rows)

        available = max(0, res.total_quantity - allocated)
        
        # Derive status
        if res.status != 'Unavailable':
            if allocated == 0:
                calc_status = 'Available'
            elif available > 0:
                calc_status = 'Partially Available'
            else:
                calc_status = 'Allocated'
        else:
            calc_status = 'Unavailable'

        result.append({
            'id': res.id,
            'name': res.name,
            'total_quantity': res.total_quantity,
            'allocated_quantity': allocated,
            'available_quantity': available,
            'status': calc_status
        })

    return result
