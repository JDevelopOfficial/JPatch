"""Extract this JPatch version's app-scoped changelog for GitHub releases."""
from pathlib import Path
import re
import sys

version = sys.argv[1]
text = Path("JPATCH-CHANGELOG.md").read_text(encoding="utf-8")
match = re.search(r"(?ms)^## " + re.escape(version) + r"(?:\s|$).*?(?=^## |\Z)", text)
if not match:
    raise SystemExit("Missing changelog entry for the release version")
print(match.group().strip())
