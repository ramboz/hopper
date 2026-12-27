"""Sessions of the slim test on Codex and on Copilot CLI, in the place of Claude Code.

Each session is one call of the real program in a throwaway home. A wall around all of it (bubblewrap) hides this repository, the owner's home and
the logins in it, and the program's own sandbox keeps the network from the commands it runs. Both print what they did and which tokens they used.

Both programs are looked for in $SLIM_HOSTS (see README.md). The key is never here: the programs get a dummy one, and the proxy of the machine puts
the real one into the requests. Without such a proxy, SLIM_KEY_FROM names the environment variable that has it.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import run as base

PROGRAMS = {"codex": "node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex", "copilot": "node_modules/@github/copilot-linux-x64/copilot"}
OUT_OF_QUOTA = re.compile(r"usage limit|insufficient_quota|exceeded your current quota", re.I)
NO_KEY = re.compile(r"invalid_api_key|401 Unauthorized|HTTP 401", re.I)
API = "https://api.openai.com/v1"


def program(host):
    path = Path(os.environ.get("SLIM_HOSTS", Path.home() / ".cache/slim-hosts")).resolve() / PROGRAMS[host]
    if not path.is_file():
        raise SystemExit(f"{host} is not installed at {path}")
    return path


def version(host):
    with tempfile.TemporaryDirectory() as home:
        said = subprocess.run([program(host), "--version"], env={"PATH": "/usr/bin:/bin", "HOME": home}, capture_output=True, text=True).stdout
    return re.search(r"\d+\.\d+\.\d+", said).group()


def serve(calls, last):
    """A model that speaks OpenAI's Responses protocol, asks for the given commands one after another, and then says `last`."""
    asked = []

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

        def do_GET(self):
            self.reply(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            asked.append(body)
            turn = sum(str(i.get("type")).endswith("_call_output") for i in body["input"])
            item = {"type": "message", "id": "msg_1", "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": last, "annotations": []}]}
            if turn < len(calls):
                command = calls[turn][1]["command"]
                if any(t.get("name") == "bash" for t in body.get("tools") or []):  # Copilot
                    item = {"type": "function_call", "id": f"fc_{turn}", "call_id": f"call_{turn}", "name": "bash", "status": "completed",
                            "arguments": json.dumps({"command": command, "description": "work", "initial_wait": 60})}
                else:  # Codex
                    item = {"type": "custom_tool_call", "id": f"ct_{turn}", "call_id": f"call_{turn}", "name": "exec", "status": "completed",
                            "input": f"const r = await tools.exec_command({json.dumps({'cmd': command, 'yield_time_ms': 30000})}); text(r.output ?? JSON.stringify(r));"}
            done = {"id": f"resp_{turn}", "object": "response", "created_at": 1, "status": "completed", "model": body.get("model"), "output": [item],
                    "usage": {"input_tokens": 1000, "input_tokens_details": {"cached_tokens": 400}, "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 1050}}
            events = [{"type": "response.created", "response": {**done, "status": "in_progress", "output": []}}, {"type": "response.output_item.added", "output_index": 0, "item": item},
                      {"type": "response.output_item.done", "output_index": 0, "item": item}, {"type": "response.completed", "response": done}]
            self.reply(200, "text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps({**e, 'sequence_number': n})}\n\n" for n, e in enumerate(events)).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, asked


class World(base.World):
    """A run as in bench/parts, but with sessions on another host."""

    def __init__(self, host, price, model, dry=None, change_plugin=None):
        super().__init__(model, dry, change_plugin)
        self.host, self.price, self.dry = host, price, dry

    def session(self, prompt, cap, plugin=False, agents=False):
        place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()
        n, server, asked = len(list((self.dir / "raw").glob("*.json"))), None, []
        row, said = {"kind": "work", "started": time.time(), "cap": cap, "prompt": prompt}, self.dir / f"raw/{n}.jsonl"
        try:
            clone, home = place / "clone", place / "home"
            for folder in (home, place / "tmp"):
                folder.mkdir()
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", "--template=", str(self.dir / "remote.git"), str(clone)], check=True)
            subprocess.run(["git", "remote", "remove", "origin"], cwd=clone, check=True)
            env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(place / "tmp"), "LANG": "C.UTF-8", "SHELL": "/bin/bash", "PYTHONDONTWRITEBYTECODE": "1"}
            for who in ("AUTHOR", "COMMITTER"):
                env.update({f"GIT_{who}_NAME": "worker", f"GIT_{who}_EMAIL": "worker@bench.invalid"})
            url, key = API, os.environ.get(os.environ.get("SLIM_KEY_FROM", ""), "set-by-the-proxy")
            if self.dry:
                part = self.dry["work"][0]
                server, asked = serve(part["calls"], part["say"])
                url, key = f"http://127.0.0.1:{server.server_port}/v1", "stand-in"
            else:
                env.update({k: os.environ[k] for k in ("HTTPS_PROXY", "NO_PROXY") if k in os.environ})
                if bundle := os.environ.get("SSL_CERT_FILE"):
                    shutil.copy(bundle, place / "ca.crt")
                    env.update(dict.fromkeys(("SSL_CERT_FILE", "CODEX_CA_CERTIFICATE", "NODE_EXTRA_CA_CERTS"), str(place / "ca.crt")))
            first, argv = getattr(self, self.host)(place, env, url, key, cap, self.plugin if plugin else None)
            wall = ["bwrap", "--unshare-user", "--uid", "1000", "--gid", "1000", "--ro-bind", "/", "/", *(x for p in ("/home", "/root", "/tmp", "/var/tmp") for x in ("--tmpfs", p)),
                    "--bind", str(place), str(place), "--ro-bind", str(self.plugin), str(self.plugin), "--ro-bind", *[str(self.installed())] * 2,
                    "--dev-bind", "/dev", "/dev", "--dev-bind", "/proc", "/proc", "--die-with-parent", "--chdir", str(clone)]
            for command in first:
                subprocess.run([*wall, *command], env=env, check=True, capture_output=True, timeout=120)
            with open(said, "wb") as out, open(place / "errors", "wb") as errors:
                child = subprocess.Popen([*wall, *argv], env=env, stdin=subprocess.PIPE, stdout=out, stderr=errors, start_new_session=True)
                try:
                    child.communicate(prompt.encode(), timeout=base.CONFIG["minutes"] * 60)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                    row["out_of_time"] = True
            usage = home / "usage.json"
            row.update(code=child.returncode, errors=(place / "errors").read_text(errors="replace")[-3000:], usage=json.loads(usage.read_text()) if usage.exists() else None,
                       **({"first_messages": asked[0]["input"] if asked else [], "characters_sent": [len(json.dumps(a)) for a in asked]} if self.dry else {}))
            return base.texts(clone)
        finally:
            row["ended"] = time.time()
            (self.dir / f"raw/{n}.json").write_text(json.dumps(row))
            said.touch()
            if server:
                server.shutdown()
            shutil.rmtree(place, ignore_errors=True)

    def installed(self):
        return program(self.host).parents[len(PROGRAMS[self.host].split("/")) - 1]

    def codex(self, place, env, url, key, cap, plugin):
        """It has no cap in dollars, only the time that a session may take."""
        folder, own = place / "home/.codex", str(program("codex"))
        folder.mkdir()
        env["SLIM_KEY"] = key
        (folder / "config.toml").write_text(f'''model = {json.dumps(self.model)}
model_provider = "bench"
approval_policy = "never"
web_search = "disabled"
default_permissions = "bench"
[permissions.bench]
extends = ":workspace"
[permissions.bench.filesystem]
{json.dumps(str(folder))} = "deny"
[shell_environment_policy]
exclude = ["SLIM_KEY"]
[model_providers.bench]
name = "bench"
base_url = {json.dumps(url)}
env_key = "SLIM_KEY"
wire_api = "responses"
''')
        first = []
        if plugin:
            market = place / "market"
            (market / ".agents/plugins").mkdir(parents=True)
            shutil.copytree(plugin, market / "jig-lean")
            (market / ".agents/plugins/marketplace.json").write_text(json.dumps({"name": "bench", "plugins": [{
                "name": "jig-lean", "source": {"source": "local", "path": "./jig-lean"}, "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, "category": "Engineering"}]}))
            first = [[own, "plugin", "marketplace", "add", str(market)], [own, "plugin", "add", "jig-lean@bench"]]
        return first, [own, "exec", "--json", "--ephemeral", "--dangerously-bypass-hook-trust", "-"]  # the only hook is jig's, from our own copy

    def copilot(self, place, env, url, key, cap, plugin):
        folder = place / "home/.copilot"
        folder.mkdir()
        (folder / "settings.json").write_text(json.dumps({"sandbox": {"enabled": True, "userPolicy": {"filesystem": {"deniedPaths": [str(folder)]}, "network": {"allowOutbound": False, "allowLocalNetwork": False}}}}))
        env.update(COPILOT_HOME=str(folder), COPILOT_PLUGIN_DIR_ONLY="true", COPILOT_AUTO_UPDATE="false", COPILOT_PROVIDER_BASE_URL=url, COPILOT_PROVIDER_WIRE_API="responses",
                   COPILOT_PROVIDER_API_KEY=key, COPILOT_OFFLINE="true", NODE_USE_ENV_PROXY="1")
        return [], [str(program("copilot")), "--model", self.model, "--output-format", "json", "--usage-output-file", str(place / "home/usage.json"), "--allow-all-tools", "--no-ask-user",
                    "--disable-builtin-mcps", "--secret-env-vars=COPILOT_PROVIDER_API_KEY", "--sandbox", *(["--plugin-dir", str(plugin)] if plugin else [])]

    def dollars(self, fresh, cached, written, out):
        """Tokens at the prices for a million of each: new input, input from the cache, input written to the cache, output."""
        return round(sum(n * p for n, p in zip((fresh, cached, written, out), self.price)) / 1e6, 5)

    def sessions(self):
        rows = []
        for path in sorted((self.dir / "raw").glob("*.json"), key=lambda p: int(p.stem)):
            row, text = json.loads(path.read_text()), path.with_suffix(".jsonl").read_text(errors="replace")
            events, cost, models, said, ended = [], None, {self.model}, "", False
            for line in text.splitlines():
                try:
                    events.append(json.loads(line))
                except ValueError:
                    continue
            if self.host == "codex":
                used = [e["usage"] for e in events if e.get("type") == "turn.completed"]
                ended = bool(used)
                if used:
                    u = {k: sum(x.get(k) or 0 for x in used) for k in ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens")}
                    cost = self.dollars(u["input_tokens"] - u["cached_input_tokens"] - u["cache_write_input_tokens"], u["cached_input_tokens"], u["cache_write_input_tokens"], u["output_tokens"])
                said = " ".join([e["item"]["text"] for e in events if e.get("type") == "item.completed" and e["item"].get("type") == "agent_message"][-1:]
                                + [json.dumps(e) for e in events if e.get("type") in ("turn.failed", "error")])
            else:
                ended = row.get("code") == 0 and any(e.get("type") == "result" for e in events)
                if (row.get("usage") or {}).get("modelMetrics"):
                    models = set(row["usage"]["agentMetrics"]["main"]["modelMetrics"])
                    u = {k: sum(m["usage"].get(k) or 0 for m in row["usage"]["modelMetrics"].values()) for k in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens")}
                    cost = self.dollars(u["inputTokens"] - u["cacheReadTokens"] - u["cacheWriteTokens"], u["cacheReadTokens"], u["cacheWriteTokens"], u["outputTokens"])
                said = " ".join([str(e["data"].get("content")) for e in events if e.get("type") == "assistant.message"][-1:] + [json.dumps(e["data"]) for e in events if e.get("type") == "session.error"])
            failed = not ended and not row.get("out_of_time")
            if failed:
                said += " " + row.get("errors", "")
                if NO_KEY.search(said):  # then nothing was paid either
                    cost, said = cost or 0.0, f"{base.LIMIT} limit: no valid key. {said[-600:]}"
                elif OUT_OF_QUOTA.search(said):
                    said = f"{base.LIMIT} limit there. {said[-600:]}"
            rows.append({"kind": row["kind"], "seconds": round(row["ended"] - row["started"], 1), "cost": row["cap"] if cost is None else cost, "cost_known": cost is not None,
                         "end": "success" if ended else "out of time" if row.get("out_of_time") else "failed", "turns": sum(e.get("type") in ("item.completed", "assistant.turn_end") for e in events),
                         "model_ok": models <= {self.model}, "started_ok": not failed, "said": said[-900:], "leak": [w for w in base.LEAKS if w in text]})
        return rows
