from datetime import datetime
from models import db


class Vendor(db.Model):
    __tablename__ = 'vendors'

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    service_type = db.Column(db.String(100), nullable=False)
    contact_number = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    availability = db.Column(db.String(30), nullable=False, default='Available')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    assignments = db.relationship('VendorAssignment', backref='vendor', lazy=True, cascade='all, delete-orphan')
    evaluations = db.relationship('VendorEvaluation', backref='vendor', lazy=True, cascade='all, delete-orphan')

    def average_rating(self):
        if not self.evaluations:
            return 0.0
        avg = sum(e.overall_rating for e in self.evaluations) / len(self.evaluations)
        return round(avg, 1)

    def to_dict(self):
        return {
            'id': self.id,
            'vendor_id': self.vendor_id,
            'name': self.name,
            'service_type': self.service_type,
            'contact_number': self.contact_number,
            'email': self.email,
            'availability': self.availability,
            'average_rating': self.average_rating(),
            'total_assignments': len(self.assignments),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f'<Vendor {self.vendor_id} - {self.name} ({self.service_type})>'


class VendorAssignment(db.Model):
    __tablename__ = 'vendor_assignments'

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.String(50), unique=True, nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False)
    service = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False, default='Assigned')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to evaluation
    evaluation = db.relationship('VendorEvaluation', backref='assignment', uselist=False, cascade='all, delete-orphan')
    # Relationship to Event
    event = db.relationship('Event', backref=db.backref('vendor_assignments', lazy=True, cascade='all, delete-orphan'))

    __table_args__ = (
        db.UniqueConstraint('event_id', 'vendor_id', name='uq_event_vendor'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'assignment_id': self.assignment_id,
            'event_id': self.event_id,
            'event_name': self.event.name if self.event else None,
            'vendor_id': self.vendor_id,
            'vendor_name': self.vendor.name if self.vendor else None,
            'service': self.service,
            'status': self.status,
            'evaluated': self.evaluation is not None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }

    def __repr__(self):
        return f'<VendorAssignment {self.assignment_id} - Event {self.event_id} Vendor {self.vendor_id}>'


class VendorEvaluation(db.Model):
    __tablename__ = 'vendor_evaluations'

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('vendor_assignments.id', ondelete='CASCADE'), nullable=False, unique=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False)
    quality_rating = db.Column(db.Integer, nullable=False, default=5)
    timeliness_rating = db.Column(db.Integer, nullable=False, default=5)
    cost_rating = db.Column(db.Integer, nullable=False, default=5)
    communication_rating = db.Column(db.Integer, nullable=False, default=5)
    overall_rating = db.Column(db.Float, nullable=False, default=5.0)
    comments = db.Column(db.Text, nullable=True)
    evaluated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def calculate_overall(self):
        scores = [self.quality_rating, self.timeliness_rating, self.cost_rating, self.communication_rating]
        return round(sum(scores) / len(scores), 1)

    def to_dict(self):
        return {
            'id': self.id,
            'assignment_id': self.assignment_id,
            'vendor_id': self.vendor_id,
            'quality_rating': self.quality_rating,
            'timeliness_rating': self.timeliness_rating,
            'cost_rating': self.cost_rating,
            'communication_rating': self.communication_rating,
            'overall_rating': self.overall_rating,
            'comments': self.comments,
            'evaluated_at': self.evaluated_at.strftime('%Y-%m-%d %H:%M:%S') if self.evaluated_at else None
        }

    def __repr__(self):
        return f'<VendorEvaluation Vendor {self.vendor_id} Rating: {self.overall_rating}/5>'
