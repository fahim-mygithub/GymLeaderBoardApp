#!/usr/bin/env python3
"""
Simple HTTP server for Workout Tracker PWA
Serves the app directory with proper MIME types
"""

import http.server
import socketserver
import os
import sys
from pathlib import Path

# Configuration
PORT = 8000
DIRECTORY = "app"

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom request handler with proper MIME types"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        # Add CORS headers for development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

        # Add proper MIME types
        if self.path.endswith('.js'):
            self.send_header('Content-Type', 'application/javascript')
        elif self.path.endswith('.css'):
            self.send_header('Content-Type', 'text/css')
        elif self.path.endswith('.json'):
            self.send_header('Content-Type', 'application/json')
        elif self.path.endswith('.svg'):
            self.send_header('Content-Type', 'image/svg+xml')
        elif self.path.endswith('.csv'):
            self.send_header('Content-Type', 'text/csv')

        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

def main():
    # Change to project directory
    os.chdir(Path(__file__).parent)

    # Check if app directory exists
    if not os.path.exists(DIRECTORY):
        print(f"Error: {DIRECTORY} directory not found!")
        sys.exit(1)

    # Create server
    with socketserver.TCPServer(("0.0.0.0", PORT), MyHTTPRequestHandler) as httpd:
        print("=" * 60)
        print(f"🚀 Workout Tracker Server Running")
        print("=" * 60)
        print(f"📱 Server started on port {PORT}")
        print(f"📂 Serving directory: {DIRECTORY}")
        print()
        print("Access the app at:")
        print(f"  Local:    http://localhost:{PORT}")
        print(f"  Network:  http://0.0.0.0:{PORT}")
        print()
        print("For cloud environments:")
        print(f"  - If using Codespaces: Use the 'Ports' tab to forward port {PORT}")
        print(f"  - If using other cloud IDE: Check your provider's port forwarding docs")
        print()
        print("To access from your phone:")
        print("  1. Get your cloud environment's public URL")
        print("  2. Make sure port 8000 is forwarded/exposed")
        print("  3. Open the URL on your phone's browser")
        print()
        print("Press Ctrl+C to stop the server")
        print("=" * 60)
        print()

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\n👋 Server stopped. Goodbye!")
            sys.exit(0)

if __name__ == "__main__":
    main()
