# Flask server for LuckyDucky dashboard
# This reads water level data from a JSON file written by the Processing sketch
# (Processing handles Arduino serial communication)

import sys
import json
import os
import time

# the web framework may not be installed in the active interpreter; fail gracefully
try:
    from flask import Flask, jsonify, send_from_directory
except ImportError as e:
    print("\nERROR: Flask is not installed in the current Python environment.")
    print("Run `python -m pip install flask` or activate the correct virtualenv and try again.")
    print(f"(interpreter: {sys.executable})\n")
    raise

# allow requests from file:// or other origins if you open the dashboard separately
try:
    from flask_cors import CORS
except ImportError:
    CORS = None

app = Flask(__name__)
if CORS:
    CORS(app)  # optional, avoids CORS errors when serving dashboard separately

# Path to water_level.json written by Processing
DATA_FILE = 'water_level.json'

print("\n✓ Flask server configured to read from Processing's water_level.json")
print("  Make sure the Processing sketch (luckyducky.pde) is running!")
print(f"  Data file: {os.path.abspath(DATA_FILE)}\n")

# keep the last good reading so we don't flap connectivity when the file
# is momentarily empty or being rewritten by Processing.
_last_level = None

def read_water_level_from_file():
    """Read the latest water level from the JSON file written by Processing.

    Returns an integer or None if no value has ever been successfully read.  The
    function also caches the last valid reading and will return it if the file
    disappears or fails to parse, preventing transient 503s on the frontend.
    """
    global _last_level
    try:
        if not os.path.exists(DATA_FILE):
            # file missing, return cached value
            # print(f"data file missing, using cached {_last_level}")
            return _last_level
        with open(DATA_FILE, 'r') as f:
            data = json.load(f)
            lvl = data.get('water_level')
            if lvl is not None:
                if lvl != _last_level:
                    print(f"[flask] updated water level to {lvl}")
                _last_level = lvl
            return _last_level
    except Exception as e:
        # print once to avoid log spam
        print(f"Warning: could not read {DATA_FILE}: {e}")
        return _last_level


@app.route('/')
def index():
    """Serve the dashboard HTML so frontend can talk to the API."""
    # assumes index.html lives in the same directory as this script
    return send_from_directory('.', 'index.html')


@app.route('/water-level', methods=['GET'])
def get_water_level():
    """Fetch the current water level from Processing's JSON file"""
    level = read_water_level_from_file()
    if level is None:
        return jsonify({"error": "Water level data not available (is Processing running?)"}), 503
    return jsonify({"water_level": int(level)})


@app.route('/stream', methods=['GET'])
def stream_data():
    """Stream sensor data continuously by polling the JSON file"""
    def generate():
        last_value = None
        while True:
            try:
                level = read_water_level_from_file()
                if level is not None and level != last_value:
                    last_value = level
                    yield f"data: {int(level)}\n\n"
            except Exception as e:
                pass
            time.sleep(1)  # Poll every second
    
    return generate(), 200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache'
    }


if __name__ == '__main__':
    print(f"🦆 LuckyDucky Flask Server")
    print(f"📡 Serving dashboard at http://127.0.0.1:5000/")
    print(f"📝 Data from Processing sketch: {os.path.abspath(DATA_FILE)}")
    print(f"\nMake sure the Processing sketch (luckyducky.pde) is running!")
    try:
        app.run(debug=True, port=5000)
    except KeyboardInterrupt:
        print("\n✓ Server stopped")