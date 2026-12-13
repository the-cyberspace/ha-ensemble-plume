"""Every language has the same keys and placeholders as English.

Covers the integration translations (strings.json and translations/*.json)
and the I18N object of the bundled card.
"""

import json
import pathlib
import re

import pytest

COMPONENT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "custom_components"
    / "ensemble_plume"
)
TRANSLATIONS = COMPONENT / "translations"
CARD = COMPONENT / "frontend" / "ensemble-plume-card.js"
LANGUAGES = ["en", "nl", "de", "fr"]
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _flatten(data: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(_flatten(value, path))
        else:
            out[path] = value
    return out


def _load(lang: str) -> dict[str, str]:
    return _flatten(json.loads((TRANSLATIONS / f"{lang}.json").read_text("utf-8")))


def _card_strings() -> dict[str, dict[str, str]]:
    code = CARD.read_text("utf-8")
    block = code[code.index("const I18N = {") : code.index("const lang = (")]
    result: dict[str, dict[str, str]] = {}
    for match in re.finditer(r"^ {4}(\w+): \{\n(.*?)^ {4}\},", block, re.M | re.S):
        pairs = re.findall(r'(\w+): "((?:[^"\\]|\\.)*)"', match.group(2))
        result[match.group(1)] = dict(pairs)
    return result


def test_translation_files_present() -> None:
    """Exactly the supported languages ship, and en.json equals strings.json."""
    assert sorted(p.stem for p in TRANSLATIONS.glob("*.json")) == sorted(LANGUAGES)
    assert json.loads((COMPONENT / "strings.json").read_text("utf-8")) == json.loads(
        (TRANSLATIONS / "en.json").read_text("utf-8")
    )


@pytest.mark.parametrize("lang", LANGUAGES[1:])
def test_integration_keys_and_placeholders(lang: str) -> None:
    """No missing or extra keys, same placeholders, no empty strings."""
    en, other = _load("en"), _load(lang)
    assert sorted(set(en) - set(other)) == [], "missing keys"
    assert sorted(set(other) - set(en)) == [], "extra keys"
    for key, text in en.items():
        assert other[key].strip(), f"empty string: {key}"
        assert set(PLACEHOLDER.findall(other[key])) == set(PLACEHOLDER.findall(text)), (
            f"placeholders differ: {key}"
        )


def test_card_languages() -> None:
    """The card has the same keys and placeholders in every language."""
    card = _card_strings()
    assert sorted(card) == sorted(LANGUAGES)
    en = card["en"]
    assert len(en) > 40
    for lang in LANGUAGES[1:]:
        other = card[lang]
        assert sorted(set(en) - set(other)) == [], f"{lang}: missing keys"
        assert sorted(set(other) - set(en)) == [], f"{lang}: extra keys"
        for key, text in en.items():
            assert other[key].strip(), f"{lang}: empty string {key}"
            assert set(PLACEHOLDER.findall(other[key])) == set(
                PLACEHOLDER.findall(text)
            ), f"{lang}: placeholders differ in {key}"


def test_card_language_picker() -> None:
    """The editor offers every supported language."""
    code = CARD.read_text("utf-8")
    for lang in LANGUAGES:
        assert f'{{ value: "{lang}", label:' in code
