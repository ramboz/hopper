"""A stand-in for the model: it asks for the given tool calls one after another. Free, and the same every time.

Claude Code itself is the real one, so its sandbox and its permission rules are what gets tested.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def serve(calls):
    """Start it on a free local port. Returns (server, requests); requests fills up with what was sent to it."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, status, kind="text/plain", body=b""):
            self.send_response(status)
            self.send_header("content-type", kind)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self.reply(200)

        def do_GET(self):
            self.reply(404)

        def do_POST(self):
            asked = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            if self.path.split("?")[0] != "/v1/messages":
                return self.reply(404)
            turn = sum(m["role"] == "assistant" for m in asked["messages"])
            block, delta, stop = ({"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}, "end_turn")
            if asked.get("tools"):
                requests.append(json.dumps(asked["messages"]))
                if turn < len(calls):
                    tool, values = calls[turn]
                    block = {"type": "tool_use", "id": f"toolu_{turn:04d}", "name": tool, "input": {}}
                    delta, stop = {"type": "input_json_delta", "partial_json": json.dumps(values)}, "tool_use"
            events = [
                {"type": "message_start", "message": {
                    "id": f"msg_{turn}", "type": "message", "role": "assistant", "model": asked["model"], "content": [],
                    "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}},
                {"type": "content_block_start", "index": 0, "content_block": block},
                {"type": "content_block_delta", "index": 0, "delta": delta},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                 "usage": {"output_tokens": 1}},
                {"type": "message_stop"}]
            self.reply(200, "text/event-stream",
                       "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, requests
