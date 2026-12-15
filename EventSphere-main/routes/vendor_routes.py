from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db
from models.vendor import Vendor, VendorAssignment, VendorEvaluation
from models.event import Event
from services.vendor_service import create_vendor, assign_vendor_to_event, evaluate_vendor

vendor_bp = Blueprint('vendor', __name__, url_prefix='/vendors')


@vendor_bp.route('/')
def list_vendors():
    """
    List vendors with search capability.
    """
    search_query = request.args.get('search', '').strip()
    service_filter = request.args.get('service', '').strip()

    query = Vendor.query

    if search_query:
        query = query.filter(
            (Vendor.name.ilike(f'%{search_query}%')) |
            (Vendor.vendor_id.ilike(f'%{search_query}%'))
        )

    if service_filter:
        query = query.filter(Vendor.service_type == service_filter)

    vendors = query.order_by(Vendor.name.asc()).all()
    service_types = ['Catering', 'Photography', 'Decoration', 'Sound System', 'Transport', 'Printing', 'Security', 'Lighting']

    return render_template(
        'vendors/list.html',
        vendors=vendors,
        service_types=service_types,
        current_search=search_query,
        current_service=service_filter
    )


@vendor_bp.route('/add', methods=['POST'])
def add_vendor():
    """
    Add a new vendor.
    """
    name = request.form.get('name', '').strip()
    service_type = request.form.get('service_type', '').strip()
    contact_number = request.form.get('contact_number', '').strip()
    email = request.form.get('email', '').strip()
    availability = request.form.get('availability', 'Available')

    if not name or not service_type or not contact_number or not email:
        flash("All vendor fields are required.", 'danger')
        return redirect(url_for('vendor.list_vendors'))

    vendor = create_vendor(name, service_type, contact_number, email, availability)
    flash(f"Vendor '{vendor.name}' ({vendor.vendor_id}) added successfully!", 'success')
    return redirect(url_for('vendor.list_vendors'))


@vendor_bp.route('/<int:vendor_id>/edit', methods=['POST'])
def edit_vendor(vendor_id):
    """
    Edit vendor details.
    """
    vendor = Vendor.query.get_or_404(vendor_id)
    vendor.name = request.form.get('name', '').strip()
    vendor.service_type = request.form.get('service_type', '').strip()
    vendor.contact_number = request.form.get('contact_number', '').strip()
    vendor.email = request.form.get('email', '').strip()
    vendor.availability = request.form.get('availability', 'Available')

    db.session.commit()
    flash(f"Vendor '{vendor.name}' updated successfully!", 'success')
    return redirect(url_for('vendor.list_vendors'))


@vendor_bp.route('/<int:vendor_id>/delete', methods=['POST'])
def delete_vendor(vendor_id):
    """
    Delete vendor.
    """
    vendor = Vendor.query.get_or_404(vendor_id)
    name = vendor.name
    db.session.delete(vendor)
    db.session.commit()
    flash(f"Vendor '{name}' removed.", 'info')
    return redirect(url_for('vendor.list_vendors'))


@vendor_bp.route('/assignments')
def assignments():
    """
    Vendor Assignments Dashboard.
    """
    event_filter = request.args.get('event_id', '').strip()
    query = VendorAssignment.query

    if event_filter:
        try:
            query = query.filter(VendorAssignment.event_id == int(event_filter))
        except (ValueError, TypeError):
            pass

    assignments = query.order_by(VendorAssignment.created_at.desc()).all()
    events = Event.query.all()
    vendors = Vendor.query.filter_by(availability='Available').all()
    statuses = ['Assigned', 'Confirmed', 'Completed', 'Cancelled']

    return render_template(
        'vendors/assignments.html',
        assignments=assignments,
        events=events,
        vendors=vendors,
        statuses=statuses,
        current_event=event_filter
    )


@vendor_bp.route('/assign', methods=['POST'])
def assign_vendor():
    """
    Assign a vendor to an event.
    """
    event_id = request.form.get('event_id')
    vendor_id = request.form.get('vendor_id')
    service = request.form.get('service', '').strip()
    status = request.form.get('status', 'Assigned')

    if not event_id or not vendor_id or not service:
        flash("Event, Vendor, and Service are required.", 'danger')
        return redirect(url_for('vendor.assignments'))

    success, result = assign_vendor_to_event(int(event_id), int(vendor_id), service, status)
    if not success:
        flash(result, 'danger')
    else:
        flash(f"Vendor assigned to event successfully! Assignment ID: {result.assignment_id}", 'success')

    return redirect(url_for('vendor.assignments'))


@vendor_bp.route('/assignments/<int:assignment_id>/status', methods=['POST'])
def update_assignment_status(assignment_id):
    """
    Update status of vendor assignment.
    """
    assignment = VendorAssignment.query.get_or_404(assignment_id)
    new_status = request.form.get('status')
    if new_status in ['Assigned', 'Confirmed', 'Completed', 'Cancelled']:
        assignment.status = new_status
        db.session.commit()
        flash(f"Assignment {assignment.assignment_id} status updated to '{new_status}'.", 'success')
    else:
        flash("Invalid status.", 'danger')

    return redirect(url_for('vendor.assignments'))


@vendor_bp.route('/assignments/<int:assignment_id>/delete', methods=['POST'])
def remove_assignment(assignment_id):
    """
    Remove vendor assignment.
    """
    assignment = VendorAssignment.query.get_or_404(assignment_id)
    asn_id = assignment.assignment_id
    db.session.delete(assignment)
    db.session.commit()
    flash(f"Assignment '{asn_id}' removed.", 'info')
    return redirect(url_for('vendor.assignments'))


@vendor_bp.route('/performance')
def performance():
    """
    Vendor Performance Ratings Dashboard.
    """
    vendors = Vendor.query.all()
    assignments = VendorAssignment.query.filter(VendorAssignment.status.in_(['Confirmed', 'Completed'])).all()
    evaluations = VendorEvaluation.query.order_by(VendorEvaluation.evaluated_at.desc()).all()

    return render_template(
        'vendors/performance.html',
        vendors=vendors,
        assignments=assignments,
        evaluations=evaluations
    )


@vendor_bp.route('/evaluate', methods=['POST'])
def evaluate():
    """
    Submit Vendor Evaluation rating.
    """
    assignment_id = request.form.get('assignment_id')
    quality = request.form.get('quality', 5)
    timeliness = request.form.get('timeliness', 5)
    cost = request.form.get('cost', 5)
    communication = request.form.get('communication', 5)
    comments = request.form.get('comments', '')

    if not assignment_id:
        flash("Please select a vendor assignment.", 'danger')
        return redirect(url_for('vendor.performance'))

    try:
        success, message = evaluate_vendor(
            assignment_id=int(assignment_id),
            quality=int(quality),
            timeliness=int(timeliness),
            cost=int(cost),
            communication=int(communication),
            comments=comments
        )
        if success:
            flash(message, 'success')
        else:
            flash(message, 'danger')
    except (ValueError, TypeError):
        flash("Invalid rating values.", 'danger')

    return redirect(url_for('vendor.performance'))
