from models import db
from models.vendor import Vendor, VendorAssignment, VendorEvaluation
from models.event import Event


def generate_next_vendor_id():
    last_v = Vendor.query.order_by(Vendor.id.desc()).first()
    if not last_v:
        return 'VND1001'
    try:
        num = int(last_v.vendor_id.replace('VND', ''))
        return f'VND{num + 1}'
    except ValueError:
        return f'VND{last_v.id + 1001}'


def generate_next_assignment_id():
    last_a = VendorAssignment.query.order_by(VendorAssignment.id.desc()).first()
    if not last_a:
        return 'ASN1001'
    try:
        num = int(last_a.assignment_id.replace('ASN', ''))
        return f'ASN{num + 1}'
    except ValueError:
        return f'ASN{last_a.id + 1001}'


def create_vendor(name, service_type, contact_number, email, availability='Available'):
    vendor_id = generate_next_vendor_id()
    vendor = Vendor(
        vendor_id=vendor_id,
        name=name.strip(),
        service_type=service_type.strip(),
        contact_number=contact_number.strip(),
        email=email.strip().lower(),
        availability=availability
    )
    db.session.add(vendor)
    db.session.commit()
    return vendor


def assign_vendor_to_event(event_id, vendor_id, service, status='Assigned'):
    # Check existing assignment
    existing = VendorAssignment.query.filter_by(event_id=event_id, vendor_id=vendor_id).first()
    if existing:
        return False, "This vendor is already assigned to this event."

    asn_id = generate_next_assignment_id()
    assignment = VendorAssignment(
        assignment_id=asn_id,
        event_id=event_id,
        vendor_id=vendor_id,
        service=service.strip(),
        status=status
    )
    db.session.add(assignment)
    db.session.commit()
    return True, assignment


def evaluate_vendor(assignment_id, quality, timeliness, cost, communication, comments=''):
    assignment = db.session.get(VendorAssignment, assignment_id)
    if not assignment:
        return False, "Vendor assignment not found."

    # Validate ratings (1-5)
    ratings = [quality, timeliness, cost, communication]
    for r in ratings:
        if not isinstance(r, (int, float)) or r < 1 or r > 5:
            return False, "Ratings must be between 1 and 5 stars."

    overall = round(sum(ratings) / len(ratings), 1)

    existing_eval = VendorEvaluation.query.filter_by(assignment_id=assignment_id).first()
    if existing_eval:
        existing_eval.quality_rating = int(quality)
        existing_eval.timeliness_rating = int(timeliness)
        existing_eval.cost_rating = int(cost)
        existing_eval.communication_rating = int(communication)
        existing_eval.overall_rating = overall
        existing_eval.comments = comments.strip()
    else:
        evaluation = VendorEvaluation(
            assignment_id=assignment_id,
            vendor_id=assignment.vendor_id,
            quality_rating=int(quality),
            timeliness_rating=int(timeliness),
            cost_rating=int(cost),
            communication_rating=int(communication),
            overall_rating=overall,
            comments=comments.strip()
        )
        db.session.add(evaluation)

    db.session.commit()
    return True, "Vendor performance evaluation recorded successfully!"
