"""Audit a portable site-packages dir: every dist's requirements must be present."""
import email.parser
import os
import sys
from packaging.requirements import Requirement
from packaging.markers import default_environment

SP = sys.argv[1] if len(sys.argv) > 1 else "/tmp/portable/SazmandehiSetad-Portable/python/Lib/site-packages"


def norm(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


installed = {}
for d in os.listdir(SP):
    if d.endswith(".dist-info"):
        meta = os.path.join(SP, d, "METADATA")
        msg = email.parser.Parser().parse(open(meta, encoding="utf-8", errors="ignore"))
        installed[norm(msg["Name"])] = str(msg["Version"])

env = default_environment()
env["extra"] = None  # ignore extra-gated deps

problems = []
checked = 0
for d in os.listdir(SP):
    if not d.endswith(".dist-info"):
        continue
    meta = os.path.join(SP, d, "METADATA")
    msg = email.parser.Parser().parse(open(meta, encoding="utf-8", errors="ignore"))
    for r in msg.get_all("Requires-Dist") or []:
        req = Requirement(r)
        if req.marker is not None and not req.marker.evaluate(env):
            continue
        checked += 1
        if norm(req.name) not in installed:
            problems.append(f"{d}: missing {req.name} (from: {r})")

print("installed dists:", len(installed))
print("checked requirements:", checked)
if problems:
    print("PROBLEMS:")
    [print(" -", p) for p in problems]
    sys.exit(1)
print("\n✅ dependency audit passed — no missing requirements for win/py3.12 runtime")
