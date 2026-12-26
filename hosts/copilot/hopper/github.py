"""Pull requests, through GitHub's REST API with the owner's `gh`."""

import json
import os
import re
import shlex

from hopper.log import Stop
from hopper.project import last_line, run


class GitHub:
    def __init__(self, url):
        found = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", url.strip())
        self.owner, name = found.groups() if found else ("{owner}", "{repo}")  # gh fills these in, for an ssh alias say
        self.root = f"repos/{self.owner}/{name}"
        if not (self.api("GET").get("permissions") or {}).get("push"):
            raise Stop("the login of `gh` may not push to this repository")

    def api(self, method, path="", **data):
        argv = [*shlex.split(os.environ.get("HOPPER_GH") or "gh"), "api", "-X", method, self.root + path]
        done = run(*argv, *(["--input", "-"] if data else []), given=json.dumps(data))
        if done.returncode:
            raise Stop(f"GitHub, {method} {path}: {last_line(done.stderr)}")
        return json.loads(done.stdout)

    def draft(self, branch, base, title, body):
        """Open a draft for the branch, or bring the pull request that is open up to date."""
        found = self.api("GET", f"/pulls?head={self.owner}:{branch}&state=open")
        if found:
            return self.api("PATCH", f"/pulls/{found[0]['number']}", title=title, body=body)
        return self.api("POST", "/pulls", title=title, body=body, head=branch, base=base, draft=True)
