import os
from datetime import datetime, date, time, timedelta
from app import create_app
from models import db
from models.venue import Venue
from models.resource import Resource
from models.event import Event, event_resources
from models.attendee import Attendee
from models.ticket import Ticket
from models.vendor import Vendor, VendorAssignment, VendorEvaluation
from models.notification import Notification
from services.registration_service import register_participant
from services.vendor_service import create_vendor, assign_vendor_to_event, evaluate_vendor

app = create_app()

def seed_database(force=False):
    with app.app_context():
        if force:
            print("Dropping all existing tables and re-creating clean schema...")
            db.drop_all()

        # Create all tables
        db.create_all()

        # Check if already seeded
        if not force and Venue.query.first() is not None:
            print("Database already contains data. Skipping seed.")
            return

        print("Seeding initial Venues...")
        v1 = Venue(name="Seminar Hall A", capacity=300, location="Sona Campus - Block 1", status="Available")
        v2 = Venue(name="Executive Conference Room", capacity=50, location="Admin Building - Floor 2", status="Available")
        v3 = Venue(name="Grand Auditorium", capacity=1000, location="Main Campus Center", status="Available")
        v4 = Venue(name="Innovation Lab", capacity=80, location="Tech Complex - Wing B", status="Available")
        v5 = Venue(name="Open Amphitheatre", capacity=500, location="South Lawn", status="Available")

        db.session.add_all([v1, v2, v3, v4, v5])
        db.session.commit()

        print("Seeding initial Resources...")
        r1 = Resource(name="HD Projector", total_quantity=5, status="Available")
        r2 = Resource(name="Wireless Microphone", total_quantity=10, status="Available")
        r3 = Resource(name="Sound System & Speakers", total_quantity=4, status="Available")
        r4 = Resource(name="Executive Chairs", total_quantity=500, status="Available")
        r5 = Resource(name="Developer Laptops", total_quantity=20, status="Available")
        r6 = Resource(name="4K Video Camera", total_quantity=3, status="Available")
        r7 = Resource(name="Event Volunteers", total_quantity=30, status="Available")
        r8 = Resource(name="Backup Diesel Generator", total_quantity=2, status="Available")

        db.session.add_all([r1, r2, r3, r4, r5, r6, r7, r8])
        db.session.commit()

        print("Seeding initial Events...")
        today = date.today()
        
        # Event 1: Tech Conference
        e1 = Event(
            name="Springboard Tech Symposium 2026",
            event_type="Conference",
            event_date=today + timedelta(days=2),
            start_time=time(9, 30),
            end_time=time(13, 0),
            expected_participants=250,
            budget=45000.0,
            status="Scheduled",
            venue_id=v1.id
        )

        # Event 2: Executive Meeting
        e2 = Event(
            name="Infosys Internship Strategy Review",
            event_type="Seminar",
            event_date=today + timedelta(days=5),
            start_time=time(14, 0),
            end_time=time(16, 30),
            expected_participants=35,
            budget=12000.0,
            status="Scheduled",
            venue_id=v2.id
        )

        # Event 3: Workshop
        e3 = Event(
            name="Full-Stack Web Development Bootcamp",
            event_type="Workshop",
            event_date=today + timedelta(days=8),
            start_time=time(10, 0),
            end_time=time(16, 0),
            expected_participants=60,
            budget=18500.0,
            status="Planning",
            venue_id=v4.id
        )

        db.session.add_all([e1, e2, e3])
        db.session.commit()

        # Allocate resources to events using association table
        db.session.execute(
            event_resources.insert(),
            [
                {'event_id': e1.id, 'resource_id': r1.id, 'quantity': 2},
                {'event_id': e1.id, 'resource_id': r2.id, 'quantity': 4},
                {'event_id': e1.id, 'resource_id': r3.id, 'quantity': 1},
                {'event_id': e1.id, 'resource_id': r7.id, 'quantity': 10},
                {'event_id': e2.id, 'resource_id': r1.id, 'quantity': 1},
                {'event_id': e2.id, 'resource_id': r2.id, 'quantity': 2},
                {'event_id': e3.id, 'resource_id': r1.id, 'quantity': 1},
                {'event_id': e3.id, 'resource_id': r5.id, 'quantity': 15},
            ]
        )
        db.session.commit()

        print("Seeding Vendors...")
        vnd1 = create_vendor("ABC Catering Services", "Catering", "9876543210", "catering@abcevents.com", "Available")
        vnd2 = create_vendor("XYZ Photography Studio", "Photography", "9876543211", "contact@xyzphoto.com", "Available")
        vnd3 = create_vendor("SoundPro Events & Audio", "Sound System", "9876543212", "info@soundpro.com", "Available")
        vnd4 = create_vendor("EventDecor & Stage Setup", "Decoration", "9876543213", "hello@eventdecor.com", "Available")

        print("Seeding Vendor Assignments...")
        s1, asn1 = assign_vendor_to_event(e1.id, vnd1.id, "Conference Lunch & High Tea Catering", "Confirmed")
        s2, asn2 = assign_vendor_to_event(e1.id, vnd2.id, "HD Photography & Live Stream", "Confirmed")
        s3, asn3 = assign_vendor_to_event(e1.id, vnd3.id, "Audium Surround Sound System", "Completed")

        print("Seeding Vendor Performance Evaluations...")
        if asn3:
            evaluate_vendor(asn3.id, quality=5, timeliness=5, cost=4, communication=5, comments="Outstanding audio mixing and punctual setup!")

        print("Seeding Participant Registrations & Digital Tickets...")
        sample_participants = [
            {"name": "Gaurav kashyap", "email": "gairav01kashyap@example.com", "phone": "9876543220", "college": "SR Institute of Management And Technology ", "department": "CSE(AI)", "event_id": e1.id},
            {"name": "Manya Nigam", "email": "nigammanya@example.com", "phone": "9876543221", "college": "National PG College ", "department": "Commerce", "event_id": e1.id},
            {"name": "Vishal Singh", "email": "vishalsinghtech04@example.com", "phone": "9696374271", "college": "SR College", "department": "Artificial Intelligence", "event_id": e2.id},
            {"name": "Amit Maurya", "email": "amit07maurya@example.com", "phone": "9876543223", "college": "SR Institute Of Management And Technology", "department": "CSE(AI)", "event_id": e3.id},
        ]

        for pdata in sample_participants:
            ok, res = register_participant(pdata)
            if ok and pdata["name"] == "Ashwin Kumar":
                res.attendance_status = "Checked In"
                db.session.commit()

        print("Database seeded successfully!")

if __name__ == '__main__':
    seed_database(force=True)
