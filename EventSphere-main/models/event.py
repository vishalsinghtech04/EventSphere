from datetime import datetime
from models import db

# Association Table for Event <-> Resource with allocated quantity
event_resources = db.Table(
    'event_resources',
    db.Column('event_id', db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), primary_key=True),
    db.Column('resource_id', db.Integer, db.ForeignKey('resources.id', ondelete='CASCADE'), primary_key=True),
    db.Column('quantity', db.Integer, nullable=False, default=1)
)


class Event(db.Model):
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    event_type = db.Column(db.String(50), nullable=False, default='Seminar')
    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    expected_participants = db.Column(db.Integer, nullable=False, default=1)
    budget = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(30), nullable=False, default='Scheduled')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Foreign key
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id', ondelete='SET NULL'), nullable=True)

    # Relationships
    resources = db.relationship(
        'Resource',
        secondary=event_resources,
        backref=db.backref('events', lazy='dynamic')
    )
    attendees = db.relationship('Attendee', backref='event', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'event_type': self.event_type,
            'event_date': self.event_date.strftime('%Y-%m-%d') if self.event_date else None,
            'start_time': self.start_time.strftime('%H:%M') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M') if self.end_time else None,
            'expected_participants': self.expected_participants,
            'budget': self.budget,
            'status': self.status,
            'venue_id': self.venue_id,
            'venue_name': self.venue.name if self.venue else 'Unassigned',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f'<Event {self.name} ({self.event_date} {self.start_time}-{self.end_time})>'
