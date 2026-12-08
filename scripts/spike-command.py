#!/usr/bin/env python3
"""Record one live-spike command without exposing signing passphrases."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sign", action="store_true")
parser.add_argument("--timeout", type=int, default=180)
parser.add_argument("label")
parser.add_argument("command", nargs=argparse.REMAINDER)
args = parser.parse_args()
if not args.command or not args.label.replace("-", "").replace("_", "").isalnum():
    parser.error("provide a safe label and command")
root = Path(__file__).resolve().parent.parent
evidence = root / "evidence/spikes"
evidence.mkdir(parents=True, exist_ok=True)
log = evidence / (args.label + ".log")
record = evidence / (args.label + ".json")
if log.exists() or record.exists():
    parser.error("evidence already exists; use a new label")
env = os.environ.copy()
env["PATH"] = str(Path.home() / ".gno/bin") + os.pathsep + env["PATH"]
env["GNOROOT"] = str(Path.home() / ".gno/src")
secret = None
if args.sign:
    secret = (Path.home() / ".config/imara-onyx/imara-dev.passphrase").read_bytes()
    env["IMARA_SPIKE_PASSWORD_STDIN"] = "1"
started = datetime.now(timezone.utc).isoformat()
clock = time.monotonic()
try:
    result = subprocess.run(args.command, input=secret, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, env=env, timeout=args.timeout)
    output, code = result.stdout, result.returncode
except subprocess.TimeoutExpired as exc:
    output, code = (exc.stdout or b"") + b"\nSPIKE RUNNER: command timed out\n", 124
if secret:
    output = output.replace(secret.strip(), b"[REDACTED PASSPHRASE]")
log.write_bytes(output)
record.write_text(json.dumps({
    "command": shlex.join(args.command), "argv": args.command,
    "cwd": str(Path.cwd()), "started_at": started,
    "finished_at": datetime.now(timezone.utc).isoformat(),
    "elapsed_seconds": time.monotonic() - clock, "exit_code": code,
    "environment": {"GNOROOT": env["GNOROOT"], "PATH_prefix": str(Path.home() / ".gno/bin")},
    "stdin": "private passphrase, omitted" if secret else "closed",
    "raw_output": str(log.relative_to(root)),
}, indent=2) + "\n")
sys.stdout.buffer.write(output)
sys.exit(code)
