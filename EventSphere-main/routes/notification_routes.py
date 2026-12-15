from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db
from models.notification import Notification

notification_bp = Blueprint('notification', __name__, url_prefix='/notifications')


@notification_bp.route('/')
def list_notifications():
    """
    Notification Inbox displaying system alerts chronologically.
    """
    type_filter = request.args.get('type', '').strip()
    query = Notification.query

    if type_filter:
        query = query.filter(Notification.notification_type == type_filter)

    notifications = query.order_by(Notification.created_at.desc()).all()
    types = ['Registration Confirmation', 'Venue Change', 'Time Change', 'Event Cancellation', 'Vendor Instruction', 'Check-In']

    return render_template(
        'notifications/index.html',
        notifications=notifications,
        types=types,
        current_type=type_filter
    )


@notification_bp.route('/<int:notification_id>/read', methods=['POST'])
def mark_read(notification_id):
    """
    Mark single notification as read.
    """
    notif = Notification.query.get_or_404(notification_id)
    notif.read_status = True
    db.session.commit()
    return redirect(url_for('notification.list_notifications'))


@notification_bp.route('/read-all', methods=['POST'])
def mark_all_read():
    """
    Mark all notifications as read.
    """
    Notification.query.filter_by(read_status=False).update({Notification.read_status: True})
    db.session.commit()
    flash("All notifications marked as read.", 'success')
    return redirect(url_for('notification.list_notifications'))
