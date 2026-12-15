from datetime import datetime
from models import db


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    notification_id = db.Column(db.String(50), unique=True, nullable=False)
    recipient_type = db.Column(db.String(50), nullable=False, default='Participant')
    recipient_id = db.Column(db.String(100), nullable=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), nullable=True)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=False, default='Registration Confirmation')
    read_status = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to Event
    event = db.relationship('Event', backref=db.backref('notifications', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self):
        return {
            'id': self.id,
            'notification_id': self.notification_id,
            'recipient_type': self.recipient_type,
            'recipient_id': self.recipient_id,
            'event_id': self.event_id,
            'event_name': self.event.name if self.event else None,
            'message': self.message,
            'notification_type': self.notification_type,
            'read_status': self.read_status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f'<Notification {self.notification_id} - {self.notification_type}>'
