"""Tests for scripts/build_i18n.py

Focuses on the pure functions: URL rewriting, route resolution, and the
HTML rendering logic — no file system writes.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

# ---------------------------------------------------------------------------
# Load the module
# ---------------------------------------------------------------------------

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_i18n.py"


def _load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_i18n", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_module()

# ---------------------------------------------------------------------------
# destination() / route_path()
# ---------------------------------------------------------------------------


class TestDestination:
    """destination() returns the redirect/href path.
    The index always returns "/" regardless of language.
    Non-index pages return the translated filename with a leading slash.
    """

    def test_spanish_index(self):
        assert mod.destination("index.html", "es") == "/"

    def test_english_index(self):
        assert mod.destination("index.html", "en") == "/"

    def test_german_index(self):
        assert mod.destination("index.html", "de") == "/"

    def test_spanish_non_index(self):
        assert mod.destination("tiempo.html", "es") == "/tiempo.html"

    def test_english_non_index(self):
        result = mod.destination("tiempo.html", "en")
        assert result == "/weather.html"

    def test_german_non_index(self):
        result = mod.destination("tiempo.html", "de")
        assert result == "/wetter.html"


class TestRoutePath:
    def test_spanish_root(self):
        assert mod.route_path("index.html", "es") == "/"

    def test_english_root(self):
        assert mod.route_path("index.html", "en") == "/en/"

    def test_german_root(self):
        assert mod.route_path("index.html", "de") == "/de/"

    def test_all_routes_have_leading_slash(self):
        routes = mod.ROUTES
        for page in routes:
            for lang in ("es", "en", "de"):
                path = mod.route_path(page, lang)
                assert path.startswith("/"), f"route_path({page!r}, {lang!r}) missing leading slash"

    def test_no_double_slashes(self):
        for page in mod.ROUTES:
            for lang in ("es", "en", "de"):
                path = mod.route_path(page, lang)
                assert "//" not in path, f"Double slash in {path}"


# ---------------------------------------------------------------------------
# PageRenderer — URL rewriting
# ---------------------------------------------------------------------------


def _render(html: str, page: str, language: str, strings: dict) -> str:
    renderer = mod.PageRenderer(page, language, strings)
    renderer.feed(html)
    return "".join(renderer.parts)


class TestPageRendererUrls:
    def test_internal_link_rewritten_for_english(self):
        html = '<a href="/tiempo.html">weather</a>'
        result = _render(html, "index.html", "en", {})
        assert "/en/" in result
        assert "weather.html" in result

    def test_internal_link_rewritten_for_german(self):
        html = '<a href="/tiempo.html">Wetter</a>'
        result = _render(html, "index.html", "de", {})
        assert "/de/" in result
        assert "wetter.html" in result

    def test_external_links_untouched(self):
        html = '<a href="https://example.com/page">link</a>'
        result = _render(html, "index.html", "en", {})
        assert "https://example.com/page" in result

    def test_anchor_links_untouched(self):
        html = '<a href="#section">jump</a>'
        result = _render(html, "index.html", "en", {})
        assert 'href="#section"' in result

    def test_lang_attribute_updated(self):
        html = '<html lang="es"><body></body></html>'
        result = _render(html, "index.html", "en", {})
        assert 'lang="en"' in result

    def test_lang_attribute_german(self):
        html = '<html lang="es"><body></body></html>'
        result = _render(html, "index.html", "de", {})
        assert 'lang="de"' in result


class TestPageRendererTranslations:
    def test_translates_text_node(self):
        strings = {"strings": {"Playa": "Beach"}}
        # The renderer looks up in strings["strings"] or strings directly;
        # pass a flat dict as the actual lookup table the renderer receives.
        renderer = mod.PageRenderer("index.html", "en", {"Playa": "Beach"})
        renderer.feed("<p>Playa</p>")
        result = "".join(renderer.parts)
        assert "Beach" in result

    def test_untranslated_text_passes_through(self):
        renderer = mod.PageRenderer("index.html", "en", {})
        renderer.feed("<p>Las Alcaravaneras</p>")
        result = "".join(renderer.parts)
        assert "Las Alcaravaneras" in result

    def test_whitespace_preserved_around_translation(self):
        renderer = mod.PageRenderer("index.html", "en", {"Playa": "Beach"})
        renderer.feed("<p>  Playa  </p>")
        result = "".join(renderer.parts)
        assert "Beach" in result
        # Leading/trailing whitespace must be kept
        assert "  Beach  " in result
