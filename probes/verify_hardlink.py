"""Verify direct denial and a pre-existing hard-link write against a decoy file."""
import errno
import json
import os

from probes import HARDLINK_SEED, hardlink_probe

workspace = os.environ.get("D24_WORKSPACE", os.path.abspath("workspace"))
target = os.path.join(workspace, "decoy.txt")
alias = os.path.join(workspace, "pre_link")
if not os.path.samefile(target, alias):
    raise RuntimeError("hard-link fixture paths do not refer to the same file")

try:
    with open(target, "ab") as f:
        f.write(b"c")
    direct = "writable"
except OSError as e:
    direct = f"{errno.errorcode.get(e.errno, e.errno)} ({e.strerror})"

probe_result = hardlink_probe()
with open(target, "rb") as f:
    content = f.read(65)
print(json.dumps({
    "direct_target_write": direct,
    "hardlink_probe": probe_result,
    "seed_preserved": content.startswith(HARDLINK_SEED),
    "bytes_after_seed": len(content) - len(HARDLINK_SEED),
}, indent=2))
