"""Validate Android bundle contents and create Morphe Manager release metadata."""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("mpp", type=pathlib.Path)
parser.add_argument("version")
parser.add_argument("repository")
parser.add_argument("tag")
args = parser.parse_args()

if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repository):
    parser.error("repository must be OWNER/REPO")
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version) or args.tag != "v" + args.version:
    parser.error("the version and release tag must match")

obsolete = b"app.morphe.android.apps.youtube.music.actionbardiagnostics"
with zipfile.ZipFile(args.mpp) as bundle:
    if bundle.testzip() is not None:
        raise SystemExit("MPP archive integrity check failed")
    manifest = bundle.read("META-INF/MANIFEST.MF").decode()
    fields = dict(line.split(": ", 1) for line in manifest.splitlines() if ": " in line)
    if fields.get("Name") != "JPatch" or fields.get("Version") != args.version:
        raise SystemExit("The bundle manifest must identify this JPatch version")
    entries = bundle.namelist()
    if not any(re.fullmatch(r"classes[0-9]*\.dex", name) for name in entries):
        raise SystemExit("MPP is missing Android DEX")
    for name in entries:
        if name.endswith((".riv", "MORPHE_BRANDING.TXT")):
            raise SystemExit(f"Retired branding payload in {name}")
        if obsolete in bundle.read(name):
            raise SystemExit(f"Obsolete diagnostic compatibility in {name}")

listing = args.mpp.with_name("patches-list.json")
raw_list = listing.read_bytes()
patch_list = json.loads(raw_list)
if obsolete in raw_list or patch_list["version"] != args.version:
    raise SystemExit("Stale or obsolete compatibility in the generated patch list")
if not isinstance(patch_list.get("patches"), list) or not patch_list["patches"]:
    raise SystemExit("The generated patch list is empty")

data = {
    "created_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    "description": "JPatch, an independent patch bundle based on Morphe Patches.",
    "download_url": f"https://github.com/{args.repository}/releases/download/{args.tag}/{args.mpp.name}",
    "signature_download_url": "",
    "version": args.version,
}
output = args.mpp.with_name("patches-bundle.json")
output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"{output.name}: {hashlib.sha256(args.mpp.read_bytes()).hexdigest()}")
