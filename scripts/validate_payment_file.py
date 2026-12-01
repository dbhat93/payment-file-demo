#!/usr/bin/env python3
"""Hook: runs after Claude writes or edits a file. If the file is a payment file in outbound/,
run the checker. A failure exits 2, which sends the message back to Claude to fix.
This runs every time, whether or not the model remembers to check."""
import json, os, subprocess, sys

try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
except Exception:
    sys.exit(0)
root = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
rel = os.path.relpath(path, root) if path else ""
if not rel.startswith("outbound" + os.sep):
    sys.exit(0)
if rel.endswith(".ach"):
    cmd = [os.path.join(root, "bin/checker"), "ach", path]
elif rel.endswith(".x937"):
    cmd = [os.path.join(root, "bin/checker"), "x937", path, "ebcdic"]
else:
    sys.exit(0)
r = subprocess.run(cmd, capture_output=True, text=True)
try:
    res = json.loads(r.stdout.strip().splitlines()[-1])
except Exception:
    res = {"ok": False, "error": (r.stdout + r.stderr).strip()}
if res.get("ok"):
    print(json.dumps({"systemMessage": f"payment-file check PASSED: {rel}"}))
    sys.exit(0)
print(f"payment-file check FAILED for {rel}: {res.get('error')}", file=sys.stderr)
sys.exit(2)
