"""Tests for the i18n translation dictionaries themselves.

These tests run directly against the real src/i18n/*.json files and catch
the most common AI-introduced mistakes: missing keys, empty strings, mismatched
structure between languages.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Load the three dictionaries once
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
I18N = ROOT / "src" / "i18n"

LANGUAGES = ("es", "en", "de")

dicts: dict[str, dict] = {
    lang: json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8"))
    for lang in LANGUAGES
}


# ---------------------------------------------------------------------------
# Structural checks
# ---------------------------------------------------------------------------


class TestDictionaryStructure:
    @pytest.mark.parametrize("lang", LANGUAGES)
    def test_top_level_sections_present(self, lang: str):
        required = {"strings", "runtime", "seo"}
        missing = required - dicts[lang].keys()
        assert not missing, f"{lang}.json is missing sections: {missing}"

    @pytest.mark.parametrize("lang", LANGUAGES)
    def test_locale_field_present(self, lang: str):
        assert "locale" in dicts[lang], f"{lang}.json missing 'locale' field"

    @pytest.mark.parametrize("lang", LANGUAGES)
    def test_locale_field_non_empty(self, lang: str):
        assert dicts[lang]["locale"].strip(), f"{lang}.json has empty 'locale'"


# ---------------------------------------------------------------------------
# Key parity — every key in es must exist in en and de and vice-versa
# ---------------------------------------------------------------------------


class TestKeyParity:
    @pytest.mark.parametrize("section", ["strings", "runtime"])
    @pytest.mark.parametrize("lang", ["en", "de"])
    def test_no_extra_keys_vs_spanish(self, section: str, lang: str):
        es_keys = set(dicts["es"].get(section, {}))
        other_keys = set(dicts[lang].get(section, {}))
        extra = other_keys - es_keys
        assert not extra, f"{lang}.json[{section!r}] has keys not in es.json: {extra}"

    @pytest.mark.parametrize("section", ["strings", "runtime"])
    @pytest.mark.parametrize("lang", ["en", "de"])
    def test_no_missing_keys_vs_spanish(self, section: str, lang: str):
        es_keys = set(dicts["es"].get(section, {}))
        other_keys = set(dicts[lang].get(section, {}))
        missing = es_keys - other_keys
        assert not missing, f"{lang}.json[{section!r}] is missing keys from es.json: {missing}"

    @pytest.mark.parametrize("lang", ["en", "de"])
    def test_seo_pages_match_spanish(self, lang: str):
        es_pages = set(dicts["es"].get("seo", {}))
        other_pages = set(dicts[lang].get("seo", {}))
        assert es_pages == other_pages, (
            f"{lang}.json seo pages don't match es.json. "
            f"Missing: {es_pages - other_pages}, extra: {other_pages - es_pages}"
        )

    @pytest.mark.parametrize("lang", ["en", "de"])
    def test_seo_keys_match_spanish(self, lang: str):
        for page, es_seo in dicts["es"].get("seo", {}).items():
            other_seo = dicts[lang].get("seo", {}).get(page, {})
            missing = set(es_seo) - set(other_seo)
            assert not missing, f"{lang}.json seo[{page!r}] missing keys: {missing}"


# ---------------------------------------------------------------------------
# Value quality checks
# ---------------------------------------------------------------------------


class TestValueQuality:
    @pytest.mark.parametrize("lang", LANGUAGES)
    @pytest.mark.parametrize("section", ["strings", "runtime"])
    def test_no_empty_translations(self, lang: str, section: str):
        empty = [k for k, v in dicts[lang].get(section, {}).items() if not str(v).strip()]
        assert not empty, f"{lang}.json[{section!r}] has empty values for keys: {empty}"

    @pytest.mark.parametrize("lang", LANGUAGES)
    def test_no_empty_seo_titles_or_descriptions(self, lang: str):
        for page, seo in dicts[lang].get("seo", {}).items():
            assert seo.get("title", "").strip(), f"{lang}.json seo[{page!r}] has empty title"
            assert seo.get("description", "").strip(), f"{lang}.json seo[{page!r}] has empty description"

    @pytest.mark.parametrize("key", list(dicts["es"].get("runtime", {}).keys()))
    def test_german_runtime_differs_from_english(self, key: str):
        """German translations should not silently match English ones (would indicate a copy-paste bug)."""
        ALLOWED_IDENTICAL = {
            "Wind", "Park", "Google Maps", "OpenStreetMap", "Instagram / Meta",
            "Facebook / Meta", "YouTube", "ES", "EN", "DE",
            "Las Palmas de Gran Canaria", "Las Alcaravaneras", "NÁYADE",
            "OpenStreetMap · Las Palmas de Gran Canaria",
        }
        de_val = dicts["de"].get("runtime", {}).get(key, "")
        en_val = dicts["en"].get("runtime", {}).get(key, "")
        if de_val and en_val and de_val == en_val:
            assert de_val in ALLOWED_IDENTICAL, (
                f"German runtime key {key!r} is identical to English ({de_val!r}) "
                "— likely a copy-paste mistake"
            )
