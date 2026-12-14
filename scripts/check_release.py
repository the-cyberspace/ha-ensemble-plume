#!/usr/bin/env python3
"""Release checks for the integration.

Usage: python3 scripts/check_release.py [--tag vX.Y.Z]
  - versions in manifest.json and pyproject.toml are the same
    (and match the tag, when given);
  - the data credit stays in the integration;
  - the card is not bundled any more (it has its own repository since 0.2.0);
  - no private network addresses or local paths in the shipped files.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "ensemble_plume"
fail = []

manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
pyproject = re.search(
    r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M
)
versions = {
    "manifest.json": manifest.get("version"),
    "pyproject.toml": pyproject.group(1) if pyproject else None,
}
if len(set(versions.values())) != 1:
    fail.append(f"versions differ: {versions}")
if "--tag" in sys.argv:
    tag = sys.argv[sys.argv.index("--tag") + 1]
    if tag.lstrip("v") != versions["manifest.json"]:
        fail.append(f"tag {tag} does not match version {versions['manifest.json']}")
if f"## {versions['manifest.json']} " not in (ROOT / "CHANGELOG.md").read_text():
    fail.append("CHANGELOG.md has no section for this version")

const = (COMPONENT / "const.py").read_text(encoding="utf-8")
for credit in ["https://open-meteo.com/", "Open-Meteo.com", "CC BY 4.0"]:
    if credit not in const:
        fail.append(f"attribution missing in const.py: {credit}")
if (COMPONENT / "frontend").exists() or (COMPONENT / "frontend.py").exists():
    fail.append(
        "the card is bundled again: it lives in the-cyberspace/ensemble-plume-card"
    )

private_ip = re.compile(
    r"\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b"
)
for path in sorted(COMPONENT.rglob("*")):
    if path.suffix not in {".py", ".js", ".json", ".yaml"}:
        continue
    text = path.read_text(encoding="utf-8")
    if private_ip.search(text):
        fail.append(f"private IP address in {path.relative_to(ROOT)}")
    for bad in ("/config/", "/local/", "/media/"):
        if bad in text:
            fail.append(f"local path {bad} in {path.relative_to(ROOT)}")

if fail:
    sys.exit("release check failed:\n  " + "\n  ".join(fail))
print(f"release checks OK ({versions['manifest.json']})")
