from datetime import datetime
from models import db


class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.String(50), unique=True, nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    registration_id = db.Column(db.String(50), db.ForeignKey('attendees.registration_id', ondelete='CASCADE'), nullable=False)
    qr_code = db.Column(db.String(255), nullable=True)
    qr_payload = db.Column(db.Text, nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'ticket_id': self.ticket_id,
            'event_id': self.event_id,
            'registration_id': self.registration_id,
            'qr_code': self.qr_code,
            'qr_payload': self.qr_payload,
            'issue_date': self.issue_date.strftime('%Y-%m-%d %H:%M:%S') if self.issue_date else None
        }

    def __repr__(self):
        return f'<Ticket {self.ticket_id} (Reg: {self.registration_id})>'
