import os
import json
import qrcode
from flask import current_app

def generate_qr_code(ticket_id, registration_id, event_id):
    """
    Generates a QR code PNG image for a given ticket.
    Encodes JSON payload containing ticket_id, registration_id, event_id.
    Saves image in static/qrcodes/ and returns relative path.
    """
    payload_dict = {
        'ticket_id': ticket_id,
        'registration_id': registration_id,
        'event_id': event_id
    }
    payload_json = json.dumps(payload_dict)

    # Ensure output directory exists
    static_dir = os.path.join(current_app.root_path, 'static')
    qr_dir = os.path.join(static_dir, 'qrcodes')
    os.makedirs(qr_dir, exist_ok=True)

    filename = f"{ticket_id}.png"
    filepath = os.path.join(qr_dir, filename)

    # Generate QR Code image
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload_json)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(filepath)

    relative_path = f"qrcodes/{filename}"
    return relative_path, payload_json
