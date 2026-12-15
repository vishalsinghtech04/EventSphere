from datetime import datetime
from models import db


class Attendee(db.Model):
    __tablename__ = 'attendees'

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    college = db.Column(db.String(150), nullable=False, default='Main Campus')
    department = db.Column(db.String(100), nullable=False, default='General')
    ticket_id = db.Column(db.String(50), nullable=True)
    attendance_status = db.Column(db.String(30), nullable=False, default='Registered')
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Foreign key
    event_id = db.Column(db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('event_id', 'email', name='uq_event_email'),
        db.UniqueConstraint('event_id', 'phone', name='uq_event_phone'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'registration_id': self.registration_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'college': self.college,
            'department': self.department,
            'ticket_id': self.ticket_id,
            'attendance_status': self.attendance_status,
            'registered_at': self.registered_at.strftime('%Y-%m-%d %H:%M:%S') if self.registered_at else None,
            'event_id': self.event_id,
            'event_name': self.event.name if self.event else None
        }

    def __repr__(self):
        return f'<Attendee {self.registration_id} - {self.name} ({self.attendance_status})>'
