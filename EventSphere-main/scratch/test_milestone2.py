import os
import sys
import unittest
from datetime import date, time, timedelta

# Ensure parent path is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db
from models.event import Event
from models.venue import Venue
from models.resource import Resource
from models.attendee import Attendee
from models.ticket import Ticket
from models.vendor import Vendor, VendorAssignment, VendorEvaluation
from models.notification import Notification
from services.registration_service import register_participant
from services.attendance_service import verify_and_checkin
from services.vendor_service import create_vendor, assign_vendor_to_event, evaluate_vendor
from services.notification_service import create_notification
from services.conflict_service import validate_event_creation

class Milestone2TestSuite(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        db.create_all()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.ctx.pop()

    def test_complete_milestone2_workflow(self):
        print("\n==================================================")
        print("RUNNING MILESTONE 2 COMPREHENSIVE 16-POINT TEST SUITE")
        print("==================================================")

        # --------------------------------------------------
        # Setup prerequisite Venue & Resource
        # --------------------------------------------------
        venue = Venue(name="Test Auditorium", capacity=500, location="Main Block", status="Available")
        res1 = Resource(name="Test Projector", total_quantity=5, status="Available")
        db.session.add_all([venue, res1])
        db.session.commit()

        # --------------------------------------------------
        # TEST 1: Create an event
        # --------------------------------------------------
        event_date = date.today() + timedelta(days=10)
        event = Event(
            name="AI & Machine Learning Summit",
            event_type="Conference",
            event_date=event_date,
            start_time=time(10, 0),
            end_time=time(13, 0),
            expected_participants=200,
            budget=25000.0,
            status="Scheduled",
            venue_id=venue.id
        )
        db.session.add(event)
        db.session.commit()

        self.assertIsNotNone(event.id)
        print("[OK] TEST 1 PASSED: Event created successfully (ID:", event.id, ")")

        # --------------------------------------------------
        # TEST 2 & 3: Register a participant & verify data stored
        # --------------------------------------------------
        reg_payload = {
            "name": "Karthik Raja",
            "email": "karthik.raja@example.com",
            "phone": "9876501234",
            "college": "National Institute of Technology",
            "department": "Computer Science",
            "event_id": event.id
        }
        success, attendee = register_participant(reg_payload)
        self.assertTrue(success)
        self.assertIsNotNone(attendee)
        self.assertEqual(attendee.name, "Karthik Raja")
        print("[OK] TEST 2 & 3 PASSED: Participant registered and stored (REG ID:", attendee.registration_id, ")")

        # --------------------------------------------------
        # TEST 4 & 5: Verify digital ticket generated with unique ID
        # --------------------------------------------------
        self.assertIsNotNone(attendee.ticket_id)
        self.assertTrue(attendee.ticket_id.startswith("TKT"))
        ticket = Ticket.query.filter_by(ticket_id=attendee.ticket_id).first()
        self.assertIsNotNone(ticket)
        print("[OK] TEST 4 & 5 PASSED: Ticket generated with unique ID (Ticket ID:", ticket.ticket_id, ")")

        # --------------------------------------------------
        # TEST 6: Verify QR code generated
        # --------------------------------------------------
        self.assertIsNotNone(ticket.qr_code)
        self.assertIsNotNone(ticket.qr_payload)
        print("[OK] TEST 6 PASSED: QR Code PNG path and JSON payload generated (QR Path:", ticket.qr_code, ")")

        # --------------------------------------------------
        # TEST 7: Try duplicate registration
        # --------------------------------------------------
        dup_success, dup_err = register_participant(reg_payload)
        self.assertFalse(dup_success)
        self.assertEqual(dup_err, "This participant is already registered for this event.")
        print("[OK] TEST 7 PASSED: Duplicate registration correctly rejected with message:", dup_err)

        # --------------------------------------------------
        # TEST 8: Verify valid ticket
        # --------------------------------------------------
        valid, msg, att = verify_and_checkin(ticket.ticket_id)
        self.assertTrue(valid)
        self.assertEqual(att.attendance_status, 'Checked In')
        print("[OK] TEST 8 & 9 PASSED: Valid ticket verified and marked Checked In (Message:", msg, ")")

        # --------------------------------------------------
        # TEST 10: Try checking in the same participant again
        # --------------------------------------------------
        dup_checkin_valid, dup_checkin_msg, _ = verify_and_checkin(ticket.ticket_id)
        self.assertFalse(dup_checkin_valid)
        self.assertEqual(dup_checkin_msg, "Participant already checked in.")
        print("[OK] TEST 10 PASSED: Duplicate check-in correctly rejected with message:", dup_checkin_msg)

        # --------------------------------------------------
        # TEST 11: Create vendor
        # --------------------------------------------------
        vendor = create_vendor(
            name="Apex Sound Systems",
            service_type="Sound System",
            contact_number="9123456789",
            email="info@apexsound.com"
        )
        self.assertIsNotNone(vendor.id)
        self.assertTrue(vendor.vendor_id.startswith("VND"))
        print("[OK] TEST 11 PASSED: Vendor created successfully (Vendor ID:", vendor.vendor_id, ")")

        # --------------------------------------------------
        # TEST 12: Assign vendor to event
        # --------------------------------------------------
        asn_ok, assignment = assign_vendor_to_event(event.id, vendor.id, "Line Array Speakers & Mixer", "Assigned")
        self.assertTrue(asn_ok)
        self.assertIsNotNone(assignment.assignment_id)
        print("[OK] TEST 12 PASSED: Vendor assigned to event (Assignment ID:", assignment.assignment_id, ")")

        # --------------------------------------------------
        # TEST 13: Update vendor assignment status
        # --------------------------------------------------
        assignment.status = "Confirmed"
        db.session.commit()
        self.assertEqual(assignment.status, "Confirmed")
        print("[OK] TEST 13 PASSED: Vendor assignment status updated to 'Confirmed'")

        # --------------------------------------------------
        # TEST 14: Add vendor performance rating
        # --------------------------------------------------
        eval_ok, eval_msg = evaluate_vendor(
            assignment_id=assignment.id,
            quality=5,
            timeliness=5,
            cost=4,
            communication=5,
            comments="Excellent audio clarity!"
        )
        self.assertTrue(eval_ok)
        self.assertEqual(vendor.average_rating(), 4.8)
        print("[OK] TEST 14 PASSED: Vendor performance evaluated (Rating:", vendor.average_rating(), "/ 5)")

        # --------------------------------------------------
        # TEST 15: Create notification
        # --------------------------------------------------
        notif = create_notification(
            recipient_type="Participant",
            recipient_id=attendee.email,
            event_id=event.id,
            message="Your ticket for AI Summit is confirmed.",
            notification_type="Registration Confirmation"
        )
        self.assertIsNotNone(notif.id)
        print("[OK] TEST 15 PASSED: Internal notification created (Notif ID:", notif.notification_id, ")")

        # --------------------------------------------------
        # TEST 16: Verify Milestone 1 functionality (Venue double booking conflict check)
        # --------------------------------------------------
        conflict_payload = {
            "name": "Overlapping Event",
            "event_type": "Workshop",
            "event_date": event_date.strftime('%Y-%m-%d'),
            "start_time": "11:00",
            "end_time": "14:00",
            "venue_id": venue.id,
            "expected_participants": 100,
            "budget": 5000.0,
            "resources": {}
        }
        is_valid, conflict_msg = validate_event_creation(conflict_payload)
        self.assertFalse(is_valid)
        self.assertIn("Scheduling Conflict", conflict_msg)
        print("[OK] TEST 16 PASSED: Milestone 1 conflict detection engine correctly caught venue double-booking conflict!")

        print("\n==================================================")
        print("ALL 16 TESTS PASSED SUCCESSFULLY!")
        print("==================================================\n")

if __name__ == '__main__':
    unittest.main()
