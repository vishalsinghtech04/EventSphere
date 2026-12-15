from models import db
from models.notification import Notification


def generate_next_notification_id():
    """
    Generates unique notification ID formatted as NOT1001, NOT1002, etc.
    """
    last_notif = Notification.query.order_by(Notification.id.desc()).first()
    if not last_notif:
        return 'NOT1001'
    try:
        num = int(last_notif.notification_id.replace('NOT', ''))
        return f'NOT{num + 1}'
    except ValueError:
        return f'NOT{last_notif.id + 1001}'


def create_notification(recipient_type, recipient_id, message, notification_type='Registration Confirmation', event_id=None):
    """
    Creates and stores an internal notification record.
    """
    notif_id = generate_next_notification_id()
    notification = Notification(
        notification_id=notif_id,
        recipient_type=recipient_type,
        recipient_id=str(recipient_id) if recipient_id else None,
        event_id=event_id,
        message=message,
        notification_type=notification_type,
        read_status=False
    )
    db.session.add(notification)
    db.session.commit()
    return notification


def get_unread_count():
    """
    Returns count of unread internal notifications.
    """
    return Notification.query.filter_by(read_status=False).count()
