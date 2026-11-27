"""Reject known upstream artwork in the source tree or its publication history."""

import argparse
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--history", action="store_true")
options = parser.parse_args()
denylist = Path(__file__).with_name("retired-branding-blobs.txt")
retired = set(denylist.read_text(encoding="ascii").split())
command = ("rev-list", "--objects", "HEAD") if options.history else ("ls-files", "--stage")
output = subprocess.check_output(["git", *command], text=True)
for line in output.splitlines():
    fields = line.split(maxsplit=3)
    object_id = fields[0 if options.history else 1]
    if object_id in retired:
        raise SystemExit("Restricted upstream branding found: " + line)
