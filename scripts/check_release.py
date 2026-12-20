#!/usr/bin/env python3
"""Release checks for the integration and its bundled card.

Usage: python3 scripts/check_release.py [--tag vX.Y.Z]
  - versions in manifest.json, pyproject.toml and the card are the same
    (and match the tag, when given);
  - the data credit stays in the integration and in the card;
  - the card makes no network requests and guards against a second copy;
  - no private network addresses or local paths in the shipped files.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "ensemble_plume"
CARD = COMPONENT / "www" / "ensemble-plume-card.js"
fail = []

manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
pyproject = re.search(
    r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M
)
card = CARD.read_text(encoding="utf-8")
card_version = re.search(r'const EPC_VERSION = "(\d+\.\d+\.\d+)";', card)
versions = {
    "manifest.json": manifest.get("version"),
    "pyproject.toml": pyproject.group(1) if pyproject else None,
    "card": card_version.group(1) if card_version else None,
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
for credit in [
    "https://open-meteo.com/",
    "Weather data by Open-Meteo.com",
    "CC BY 4.0",
    "ECMWF",
]:
    if credit not in card:
        fail.append(f"attribution missing in the card: {credit}")
if "fetch(" in card or "XMLHttpRequest" in card:
    fail.append("the card must not make network requests")
if "if (customElements.get(TAG)) return;" not in card:
    fail.append("the card must not define its element twice (customElements.get)")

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
