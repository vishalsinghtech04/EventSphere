from flask import Flask, render_template
from config import Config
from models import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    # Register blueprints
    from routes.main_routes import main_bp
    from routes.event_routes import event_bp
    from routes.venue_routes import venue_bp
    from routes.resource_routes import resource_bp
    from routes.schedule_routes import schedule_bp
    from routes.report_routes import report_bp
    from routes.registration_routes import registration_bp
    from routes.ticket_routes import ticket_bp
    from routes.attendance_routes import attendance_bp
    from routes.vendor_routes import vendor_bp
    from routes.notification_routes import notification_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(event_bp)
    app.register_blueprint(venue_bp)
    app.register_blueprint(resource_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(registration_bp)
    app.register_blueprint(ticket_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(vendor_bp)
    app.register_blueprint(notification_bp)

    # Context Processor for unread notifications count across templates
    @app.context_processor
    def inject_unread_notifications():
        from services.notification_service import get_unread_count
        try:
            return dict(unread_notifications_count=get_unread_count())
        except Exception:
            return dict(unread_notifications_count=0)

    # Register Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('500.html'), 500

    # Create tables automatically inside app context
    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)