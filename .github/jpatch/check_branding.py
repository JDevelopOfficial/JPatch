"""Reject known upstream artwork in the source tree or its publication history."""

import argparse
import hashlib
import json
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

# Check working-tree bytes as well as indexed objects. Imports protect these
# paths, and a changed or missing asset must stop the candidate before commit.
manifest = Path('docs/branding/manifest.json')
if Path('.github/jpatch/generate_branding.py').exists() and not manifest.exists():
    raise SystemExit('Permanent JPatch artwork manifest is missing')
if manifest.exists():
    assets = json.loads(manifest.read_text(encoding='utf-8'))
    for name, expected in assets.items():
        path = Path(name)
        if path.is_absolute() or '..' in path.parts or not path.is_file():
            raise SystemExit('Missing or invalid JPatch artwork path: ' + name)
        data = path.read_bytes()
        if path.suffix != '.png':
            data = data.replace(b'\r\n', b'\n')
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit('JPatch artwork drift: ' + name)
    about = Path('extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/AboutDialogStyle.java')
    if about.exists() and 'static final String LOGO = JPatchArtwork.LOGO;' not in about.read_text(encoding='utf-8'):
        raise SystemExit('About screen no longer uses JPatch artwork')
    print(f'Verified {len(assets)} permanent JPatch assets')
print('Branding audit passed')
