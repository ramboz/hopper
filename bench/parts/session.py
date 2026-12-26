#!/usr/bin/env python3
"""Stands in the PATH as `claude`: starts the real Claude Code and keeps a copy of what it prints, for each session of a run.

In a dry run it also puts a stand-in in the place of the model. Claude Code, its sandbox, the plugin and its hook are the real ones then
too, and nothing is paid. session.json beside it says what to do.
"""

import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def serve(calls, last):
    """A model that asks for the given tool calls, one after another, and then says `last`."""
    seen, first = [], {}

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
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": last}, "end_turn"
            if asked.get("tools"):
                seen.append(len(json.dumps([asked.get("system"), asked["tools"], asked["messages"]])))
                first.update({} if first else {"messages": asked["messages"]})
                if turn < len(calls):
                    block = {"type": "tool_use", "id": f"toolu_{turn:04d}", "name": calls[turn][0], "input": {}}
                    delta, stop = {"type": "input_json_delta", "partial_json": json.dumps(calls[turn][1])}, "tool_use"
            events = [
                {"type": "message_start", "message": {"id": f"msg_{turn}", "type": "message", "role": "assistant", "model": asked["model"],
                                                      "content": [], "stop_reason": None, "stop_sequence": None,
                                                      "usage": {"input_tokens": 1, "output_tokens": 1}}},
                {"type": "content_block_start", "index": 0, "content_block": block},
                {"type": "content_block_delta", "index": 0, "delta": delta}, {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 1}},
                {"type": "message_stop"}]
            self.reply(200, "text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen, first


def main():
    here = Path(__file__).resolve().parent
    about = json.loads((here / "session.json").read_text())
    raw, given, env = Path(about["raw"]), sys.stdin.read(), dict(os.environ)
    tools = sys.argv[sys.argv.index("--tools") + 1].split(",")
    kind = "review" if "Bash" not in tools else "plan" if "Agent" in tools else "work"
    n = len(list(raw.glob("*.json")))
    row = {"kind": kind, "started": time.time(), "cap": float(sys.argv[sys.argv.index("--max-budget-usd") + 1]), "prompt": given}
    (raw / f"{n}.json").write_text(json.dumps(row))
    (raw / f"{n}.jsonl").touch()
    if about["dry"]:
        before = sum(json.loads(p.read_text())["kind"] == kind for p in raw.glob("*.json")) - 1
        part = (about["dry"][kind] + [{"calls": [], "say": "nothing"}] * 9)[before]
        last = part["say"]
        if kind == "review":
            last = last.replace("WORD", Path("change.diff").read_text().split()[-1])
        server, seen, first = serve(part["calls"], last)
        env.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}", ANTHROPIC_API_KEY="stand-in")
    child = subprocess.Popen([about["claude"], *sys.argv[1:]], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    child.stdin.write(given.encode("utf-8", "replace"))
    child.stdin.close()
    with open(raw / f"{n}.jsonl", "wb") as copy:
        for line in child.stdout:
            copy.write(line)
            copy.flush()
            sys.stdout.buffer.write(line)
            sys.stdout.flush()
    code = child.wait()
    row.update(ended=time.time(), code=code, **({"characters_sent": seen, "first_messages": first} if about["dry"] else {}))
    (raw / f"{n}.json").write_text(json.dumps(row))
    return code


if __name__ == "__main__":
    sys.exit(main())
