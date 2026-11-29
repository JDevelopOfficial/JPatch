"""Reject private publication paths and recognizable credentials without printing them."""
import argparse
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--history", action="store_true")
args = parser.parse_args()
paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
if args.history:
    objects = subprocess.check_output(["git", "rev-list", "--objects", "HEAD"], text=True)
    paths += [line.split(" ", 1)[1] for line in objects.splitlines() if " " in line]
private = re.compile(r"(^|/)(local\.properties|\.env(?:\..*)?|credentials|id_rsa|id_ed25519|google-services\.json)$|\.(apk|aab|jks|keystore|pem|p12|log)$|(^|/)(\.aws|\.codex|\.agents|\.local-tools)/", re.I)
for path in paths:
    if private.search(path):
        raise SystemExit("Private/local path found; review publication inventory locally")
secrets = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16}")
for path in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
    if path and Path(path).is_file() and secrets.search(Path(path).read_bytes()):
        raise SystemExit("Possible credential found; review locally (value redacted)")
if args.history:
    # Stream each reachable object once. Never print its contents.
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as batch:
        for line in objects.splitlines():
            oid = line.split(" ", 1)[0]
            batch.stdin.write(oid.encode("ascii") + b"\n")
            batch.stdin.flush()
            _, kind, size = batch.stdout.readline().split()
            payload = batch.stdout.read(int(size))
            if batch.stdout.read(1) != b"\n":
                raise SystemExit("Incomplete Git object during history audit")
            if kind in (b"blob", b"commit") and secrets.search(payload):
                batch.kill()
                raise SystemExit("Possible historical credential found (value redacted)")
        batch.stdin.close()
print("Publication path/credential checks passed; manual license/artwork review still required")
