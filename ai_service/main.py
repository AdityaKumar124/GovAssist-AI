"""
GovAssist AI — HTTP API Gateway for RAG & Eligibility Service
Provides standard RESTful JSON endpoints:
- GET  /health
- POST /retrieve
- POST /evaluate
- POST /query
"""

import json
import sys
import os

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from ai_service.service import GovAssistAIService

# Global service instance
ai_service = GovAssistAIService()

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

class AIServiceRequestHandler(BaseHTTPRequestHandler):

    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(204)
        self._set_cors_headers()
        self.end_headers()

    def _send_json(self, status_code: int, data: dict):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, ai_service.get_health())
        else:
            self.send_response(404)
            self._set_cors_headers()
            self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)
        try:
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
        except Exception:
            payload = {}

        if self.path == "/retrieve":
            query = payload.get("query", "")
            top_k = payload.get("top_k", 5)
            state_filter = payload.get("state_filter")
            results = ai_service.retrieve(query=query, top_k=top_k, state_filter=state_filter)
            self._send_json(200, {"query": query, "results": results})

        elif self.path == "/evaluate":
            profile = payload.get("profile", {})
            eval_data = ai_service.evaluate_profile(profile)
            self._send_json(200, eval_data)

        elif self.path == "/query":
            query = payload.get("query", "")
            profile = payload.get("profile")
            language = payload.get("language", "en")
            response = ai_service.answer_query(query=query, profile=profile, language=language)
            self._send_json(200, response)

        else:
            self.send_response(404)
            self._set_cors_headers()
            self.end_headers()

def run_server(port: int = 8000):
    server_address = ("127.0.0.1", port)
    httpd = ThreadedHTTPServer(server_address, AIServiceRequestHandler)
    print(f"GovAssist AI Service running at http://127.0.0.1:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AI Service...")
        httpd.server_close()

if __name__ == "__main__":
    port = int(os.environ.get("AI_SERVICE_PORT", 8000))
    run_server(port)
