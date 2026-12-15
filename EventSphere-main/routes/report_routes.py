from flask import Blueprint, render_template, request
from services.report_service import get_reports_data

report_bp = Blueprint('report', __name__, url_prefix='/reports')


@report_bp.route('/')
def index():
    """
    Analytics & Reports view.
    """
    data = get_reports_data()
    return render_template('reports/index.html', reports=data)
