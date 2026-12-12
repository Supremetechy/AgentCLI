
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.parse import urlsplit

tasks = [
    {"id": 1, "title": "Test AgentCLI", "completed": False},
    {"id": 2, "title": "Publish GitHub release", "completed": False}
]


class TaskAPI(BaseHTTPRequestHandler):

    def respond(self, data, status=200):
        payload = json.dumps(data, indent=2).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlsplit(self.path).path

        if path == "/tasks":
            return self.respond(tasks)

        if path.startswith("/tasks/"):
            task_id = path.split("/")[-1]

            for task in tasks:
                if str(task["id"]) == task_id:
                    return self.respond(task)

        self.respond({"error": "Not found"}, 404)

    def do_POST(self):
        if urlsplit(self.path).path != "/tasks":
            return self.respond({"error": "Not found"}, 404)

        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 65536:
                raise ValueError("Invalid body size")

            data = json.loads(self.rfile.read(length))

            if not isinstance(data, dict):
                raise ValueError("Expected JSON object")

            title = data.get("title")

            if not isinstance(title, str) or not title.strip():
                raise ValueError("Title is required")

            task = {
                "id": len(tasks) + 1,
                "title": title,
                "completed": False
            }

            tasks.append(task)
            self.respond(task, 201)

        except (ValueError, TypeError):
            self.respond({"error": "Invalid request"}, 400)


if __name__ == "__main__":
    print("AgentCLI mock API running at http://127.0.0.1:8080")
    HTTPServer(("127.0.0.1", 8080), TaskAPI).serve_forever()

