from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db
from models.resource import Resource
from models.event import Event, event_resources
from services.resource_service import get_resource_utilization

resource_bp = Blueprint('resource', __name__, url_prefix='/resources')


@resource_bp.route('/')
def list_resources():
    """
    List resources with live availability stock and status badges.
    """
    search_query = request.args.get('search', '').strip()
    resources_data = get_resource_utilization()

    if search_query:
        resources_data = [
            r for r in resources_data
            if search_query.lower() in r['name'].lower()
        ]

    return render_template('resources/list.html', resources=resources_data, current_search=search_query)


@resource_bp.route('/add', methods=['POST'])
def add_resource():
    """
    Add a new resource item to inventory.
    """
    name = request.form.get('name', '').strip()
    total_quantity = request.form.get('total_quantity', 1)
    status = request.form.get('status', 'Available')

    if not name:
        flash("Resource name is required.", 'danger')
        return redirect(url_for('resource.list_resources'))

    try:
        total_quantity = int(total_quantity)
        if total_quantity <= 0:
            flash("Quantity must be a positive integer.", 'danger')
            return redirect(url_for('resource.list_resources'))
    except (ValueError, TypeError):
        flash("Invalid quantity value.", 'danger')
        return redirect(url_for('resource.list_resources'))

    # Check duplicate resource name (case-insensitive)
    existing = Resource.query.filter(db.func.lower(Resource.name) == name.lower()).first()
    if existing:
        flash(f"A resource named '{name}' already exists.", 'danger')
        return redirect(url_for('resource.list_resources'))

    resource = Resource(name=name, total_quantity=total_quantity, status=status)
    db.session.add(resource)
    db.session.commit()

    flash(f"Resource '{name}' added to inventory!", 'success')
    return redirect(url_for('resource.list_resources'))


@resource_bp.route('/<int:resource_id>/edit', methods=['POST'])
def edit_resource(resource_id):
    """
    Edit resource quantity or status.
    """
    resource = Resource.query.get_or_404(resource_id)
    name = request.form.get('name', '').strip()
    total_quantity = request.form.get('total_quantity', 1)
    status = request.form.get('status', 'Available')

    if not name:
        flash("Resource name is required.", 'danger')
        return redirect(url_for('resource.list_resources'))

    try:
        total_quantity = int(total_quantity)
        if total_quantity <= 0:
            flash("Quantity must be a positive integer.", 'danger')
            return redirect(url_for('resource.list_resources'))
    except (ValueError, TypeError):
        flash("Invalid quantity value.", 'danger')
        return redirect(url_for('resource.list_resources'))

    if name.lower() != resource.name.lower() and Resource.query.filter(db.func.lower(Resource.name) == name.lower()).first():
        flash(f"A resource named '{name}' already exists.", 'danger')
        return redirect(url_for('resource.list_resources'))

    resource.name = name
    resource.total_quantity = total_quantity
    resource.status = status

    db.session.commit()
    flash(f"Resource '{resource.name}' updated successfully!", 'success')
    return redirect(url_for('resource.list_resources'))


@resource_bp.route('/<int:resource_id>/delete', methods=['POST'])
def delete_resource(resource_id):
    """
    Delete resource item from inventory.
    """
    resource = Resource.query.get_or_404(resource_id)
    name = resource.name

    # Check if resource is currently allocated to active/scheduled events
    allocated_count = db.session.query(event_resources).filter(
        event_resources.c.resource_id == resource_id
    ).count()

    if allocated_count > 0:
        flash(f"Cannot delete '{name}' as it is currently linked to {allocated_count} event allocation(s).", 'danger')
        return redirect(url_for('resource.list_resources'))

    db.session.delete(resource)
    db.session.commit()
    flash(f"Resource '{name}' removed from inventory.", 'info')
    return redirect(url_for('resource.list_resources'))
