#!/usr/bin/env python3
"""
SENSEI Save Server
HTTP server for serving lessons and persisting gate data via Librarian

Usage:
    python save_server.py [port]
    Default port: 8080

Endpoints:
    GET  /*              - Serve static files (lessons, CSS, JS, Hub)
    GET  /api/student    - Get full student profile and mastery data
    GET  /api/library    - Get full knowledge graph (library.json)
    GET  /api/concepts   - Get list of all concepts with basic info
    GET  /api/mastery    - Get mastery data for all concepts
    POST /api/save       - Receive gate data, persist to student.json
"""

import json
import sys
import os
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# Add project root to path for imports
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from librarian.core.librarian import Librarian


class SenseiHandler(SimpleHTTPRequestHandler):
    """HTTP handler for SENSEI lesson server"""

    def __init__(self, *args, librarian=None, **kwargs):
        self.librarian = librarian or Librarian()
        super().__init__(*args, **kwargs)

    def end_headers(self):
        """Add CORS headers to all responses"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        """Handle GET requests - API endpoints or static files"""
        parsed = urlparse(self.path)

        # API endpoints
        if parsed.path == '/api/student':
            self.handle_get_student()
        elif parsed.path == '/api/library':
            self.handle_get_library()
        elif parsed.path == '/api/concepts':
            self.handle_get_concepts()
        elif parsed.path == '/api/mastery':
            self.handle_get_mastery()
        else:
            # Fall back to static file serving
            super().do_GET()

    def handle_get_student(self):
        """GET /api/student - Return full student profile and data"""
        try:
            student_data = self.librarian.get_student_data()
            self.send_json(student_data)
        except Exception as e:
            self.send_json_error(500, f'Failed to load student data: {e}')

    def handle_get_library(self):
        """GET /api/library - Return full knowledge graph"""
        try:
            # Read library.json directly
            library_path = os.path.join(PROJECT_ROOT, 'librarian', 'core', 'library.json')
            with open(library_path, 'r', encoding='utf-8') as f:
                library_data = json.load(f)
            self.send_json(library_data)
        except Exception as e:
            self.send_json_error(500, f'Failed to load library: {e}')

    def handle_get_concepts(self):
        """GET /api/concepts - Return list of concepts with basic info"""
        try:
            nodes = self.librarian.get_all_nodes()
            # Return simplified concept list for Hub
            concepts = []
            for node in nodes:
                concepts.append({
                    'id': node.get('id'),
                    'title': node.get('title'),
                    'layer': node.get('layer'),
                    'sub_topics': node.get('sub_topics', [])
                })
            self.send_json({'concepts': concepts, 'count': len(concepts)})
        except Exception as e:
            self.send_json_error(500, f'Failed to load concepts: {e}')

    def handle_get_mastery(self):
        """GET /api/mastery - Return mastery data for all concepts"""
        try:
            student_data = self.librarian.get_student_data()
            mastery = student_data.get('mastery', {})
            # Remove schema key if present
            mastery_clean = {k: v for k, v in mastery.items() if not k.startswith('_')}
            self.send_json({'mastery': mastery_clean})
        except Exception as e:
            self.send_json_error(500, f'Failed to load mastery data: {e}')

    def do_POST(self):
        """Handle POST requests"""
        parsed = urlparse(self.path)

        if parsed.path == '/api/save':
            self.handle_save()
        else:
            self.send_error(404, 'Not Found')

    def handle_save(self):
        """Handle POST /api/save - persist gate data via Librarian (upsert)"""
        try:
            # Read request body
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length == 0:
                self.send_json_error(400, 'Empty request body')
                return

            body = self.rfile.read(content_length)
            gate_data = json.loads(body.decode('utf-8'))

            # Validate required fields
            if 'lesson_id' not in gate_data:
                self.send_json_error(400, 'Missing lesson_id')
                return

            if 'session_id' not in gate_data:
                self.send_json_error(400, 'Missing session_id')
                return

            # Transform to session format
            session_data = self.transform_to_session(gate_data)

            # Upsert via Librarian (update if exists, insert if not)
            session_id = self.librarian.upsert_session(session_data)

            # Send success response
            self.send_json({
                'status': 'saved',
                'session_id': session_id,
                'gates_saved': len(gate_data.get('gates', []))
            })

            print(f"[SAVE] Session {session_id} saved for lesson {gate_data['lesson_id']}")

        except json.JSONDecodeError as e:
            self.send_json_error(400, f'Invalid JSON: {e}')
        except Exception as e:
            print(f"[ERROR] Save failed: {e}")
            self.send_json_error(500, f'Server error: {e}')

    def transform_to_session(self, gate_data):
        """
        Transform frontend gate data to Librarian session format

        Input (from frontend):
        {
            "session_id": "session_20260130_143000_a1b2",
            "lesson_id": "rotation_matrices",
            "started_at": "2026-01-30T14:00:00Z",
            "gates": [
                {
                    "gate_id": "gate_rm_01",
                    "type": "ARTICULATE",
                    "response": "...",
                    "attempts": 1,
                    "submitted_at": "2026-01-30T14:15:00Z"
                }
            ],
            "navigation": {
                "current_phase": 5,
                "total_phases": 6
            },
            "completed_at": "2026-01-30T14:45:00Z" (optional)
        }

        Output (for Librarian):
        {
            "session_id": "session_20260130_143000_a1b2",
            "date": "2026-01-30",
            "type": "lesson",
            "lesson_id": "rotation_matrices",
            "concepts": ["rotation_matrices"],
            "started_at": "2026-01-30T14:00:00Z",
            "completed_at": "2026-01-30T14:45:00Z",
            "gate_responses": [...],
            "navigation": {...}
        }
        """
        # Use session_id from frontend (frontend owns the ID)
        session_id = gate_data.get('session_id')

        # Parse date from started_at or use today
        started_at = gate_data.get('started_at')
        if started_at:
            date_str = started_at[:10]  # Extract YYYY-MM-DD
        else:
            date_str = datetime.now().strftime('%Y-%m-%d')

        # Build gate responses list
        gate_responses = []
        for gate in gate_data.get('gates', []):
            gate_responses.append({
                'gate_id': gate.get('gate_id'),
                'gate_type': gate.get('type'),
                'response': gate.get('response'),
                'attempt': gate.get('attempts', 1),
                'submitted_at': gate.get('submitted_at')
            })

        session = {
            'session_id': session_id,
            'date': date_str,
            'type': 'lesson',
            'lesson_id': gate_data.get('lesson_id'),
            'sub_topic_id': gate_data.get('sub_topic_id'),  # Sub-topic within concept
            'concepts': [gate_data.get('lesson_id')],  # Concept = lesson ID
            'started_at': gate_data.get('started_at'),
            'completed_at': gate_data.get('completed_at'),
            'gate_responses': gate_responses,
            'navigation': gate_data.get('navigation', {})
        }

        return session

    def send_json(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_json_error(self, code, message):
        """Send JSON error response"""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'status': 'error',
            'message': message
        }).encode('utf-8'))

    def log_message(self, format, *args):
        """Custom logging - only log API calls"""
        try:
            if args and isinstance(args[0], str) and ' ' in args[0]:
                path = args[0].split()[1]
                if path.startswith('/api/'):
                    print(f"[{self.log_date_time_string()}] {format % args}")
        except (IndexError, AttributeError):
            pass


def create_handler_class(librarian):
    """Create handler class with shared Librarian instance"""
    class Handler(SenseiHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, librarian=librarian, **kwargs)
    return Handler


def run_server(port=8080):
    """Start the SENSEI server"""
    # Create shared Librarian instance
    librarian = Librarian()

    # Create handler with librarian
    handler_class = create_handler_class(librarian)

    # Create and start server
    server = HTTPServer(('localhost', port), handler_class)

    print("=" * 60)
    print("  SENSEI Server")
    print("=" * 60)
    print(f"  Running at: http://localhost:{port}")
    print()
    print("  Hub:")
    print(f"    Courtyard:  http://localhost:{port}/hub/courtyard.html")
    print()
    print("  API Endpoints:")
    print(f"    GET  /api/student   - Student profile & mastery")
    print(f"    GET  /api/library   - Full knowledge graph")
    print(f"    GET  /api/concepts  - Concept list with sub-topics")
    print(f"    GET  /api/mastery   - Mastery data only")
    print(f"    POST /api/save      - Save lesson gate data")
    print("=" * 60)
    print("  Press Ctrl+C to stop")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")
        server.shutdown()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_server(port)
