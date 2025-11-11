from flask import Flask, render_template, send_file, session
from flask_cors import CORS
from vc import split_image, reconstruct_image, generate_mask
from steganography import embed, extract
from PIL import Image
import uuid
import io
import logging
import numpy as np

# Initialize the Flask application
app = Flask(__name__)
app.secret_key = 'a_secure_random_secret_key'  # Replace with a real secret key in production
CORS(app)  # Enable CORS for all routes

# --- Server Setup ---
# Load the cover image and Share-2 once at startup to avoid repeated file I/O
try:
    COVER_IMAGE_PATH = 'static/images/cover.png'
    SHARE2_PATH = 'static/images/share2.png'

    # Open the images and keep them in memory
    share2_img = Image.open(SHARE2_PATH)
    share2_dims = share2_img.size
except FileNotFoundError as e:
    app.logger.error(f"Error loading initial images: {e}")
    # In a real application, you might want to exit or handle this more gracefully
    share2_img = None
    share2_dims = (0, 0)

# --- Routes ---
@app.route('/')
def index():
    """Serves the main HTML page."""
    return render_template('index.html')

@app.route('/get-token')
def get_token():
    """Generates and returns a new session token."""
    session['token'] = str(uuid.uuid4())
    return {'token': session['token']}

@app.route('/auth/stego')
def get_stego_image():
    """
    Generates a stego image with the session token and a dynamic Share-2 embedded.
    """
    if not share2_img:
        return "Server error: Image assets not loaded.", 500

    # Use the existing session token
    if 'token' not in session:
        return "Session token not found.", 400
    session_token = session['token']

    # Generate the dynamic Share-2
    mask = generate_mask(session_token, share2_dims)
    share2_array = np.array(share2_img, dtype=np.uint8)
    dynamic_share2_array = np.bitwise_xor(share2_array, mask)
    dynamic_share2_img = Image.fromarray(dynamic_share2_array)

    # Embed the session token and dynamic Share-2 into the cover image
    try:
        stego_img = embed(COVER_IMAGE_PATH, dynamic_share2_img, session_token, app.logger)
        if not stego_img:
            return "Error creating stego image: embed function returned None.", 500
    except Exception as e:
        return f"Exception during embedding: {e}", 500


    # Save the stego image to a byte buffer to serve it directly
    byte_io = io.BytesIO()
    stego_img.save(byte_io, 'PNG')
    byte_io.seek(0)

    # Return the image with cache-control headers to prevent reuse
    response = send_file(byte_io, mimetype='image/png')
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response

# --- Main Execution ---
if __name__ == '__main__':
    app.run(debug=True)
