"""
VTT Web Server - Serves the web UI and REST API for the engine.
Run: python web/server.py
"""

import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import Engine
from engine.api import (
    spawn_token, move_token, remove_token, roll_dice,
    apply_damage, update_hp, start_combat, end_turn, get_game_state
)
from modules.dice_module import DiceModule

# Global engine instance
engine = Engine()
engine.load_module(DiceModule())

WEB_DIR = os.path.dirname(os.path.abspath(__file__))


class VTTHandler(SimpleHTTPRequestHandler):
    """HTTP handler for VTT API and static files."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/state':
            self._json_response(get_game_state(engine))
        elif path == '/api/health':
            self._json_response({"status": "ok"})
        else:
            # Serve static files
            super().do_GET()

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length else b'{}'
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {}

        path = urlparse(self.path).path

        try:
            if path == '/api/spawn_token':
                result = spawn_token(
                    engine,
                    data.get('name', 'Token'),
                    data.get('type', 'monster'),
                    data.get('x', 0),
                    data.get('y', 0),
                    data.get('hp', 10),
                    data.get('max_hp')
                )
            elif path == '/api/move_token':
                result = move_token(engine, data['token_id'], data['x'], data['y'])
            elif path == '/api/remove_token':
                result = remove_token(engine, data['token_id'])
            elif path == '/api/roll_dice':
                result = roll_dice(engine, data.get('expression', '1d20'))
            elif path == '/api/apply_damage':
                result = apply_damage(engine, data['token_id'], data['amount'])
            elif path == '/api/update_hp':
                result = update_hp(engine, data['token_id'], data['value'])
            elif path == '/api/start_combat':
                result = start_combat(engine)
            elif path == '/api/end_turn':
                result = end_turn(engine)
            else:
                result = {"error": f"Unknown endpoint: {path}"}
        except Exception as e:
            result = {"error": str(e)}

        self._json_response(result)

    def _json_response(self, data, status=200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', len(body))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"[Server] {args[0]}")


def main():
    port = 8080
    server = HTTPServer(('0.0.0.0', port), VTTHandler)
    print(f"🎲 VTT Server running at http://localhost:{port}")
    print(f"   Open http://localhost:{port}/index.html in your browser")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Server] Shutting down")
        server.shutdown()


if __name__ == '__main__':
    main()
