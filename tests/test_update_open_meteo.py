"""Tests for scripts/update_open_meteo.py

Strategy: import the pure functions directly and test them without hitting
any network, file system, or external service. All I/O is stubbed at the
boundary (fetch_json, Path.write_text, etc.) so the suite stays fast and
deterministic.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Load the script as a module without executing main()
# ---------------------------------------------------------------------------

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update_open_meteo.py"


def _load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("update_open_meteo", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_module()

# ---------------------------------------------------------------------------
# Fixtures: minimal valid API payloads that mirror the real Open-Meteo shape
# ---------------------------------------------------------------------------

FORECAST_PAYLOAD: dict = {
    "current": {
        "time": "2026-11-26T12:15",
        "interval": 900,
        "temperature_2m": 22.4,
        "apparent_temperature": 20.7,
        "weather_code": 0,
        "wind_speed_10m": 21.2,
        "wind_direction_10m": 18,
        "wind_gusts_10m": 41.8,
    },
    "hourly": {
        "time": ["2026-11-26T00:00", "2026-11-26T01:00"],
        "temperature_2m": [20.0, 21.0],
        "precipitation_probability": [0, 5],
        "weather_code": [0, 1],
        "wind_speed_10m": [15.0, 16.0],
        "wind_direction_10m": [10, 15],
        "wind_gusts_10m": [25.0, 28.0],
    },
    "daily": {
        "time": ["2026-11-26", "2026-11-27"],
        "weather_code": [0, 1],
        "temperature_2m_max": [24.0, 23.5],
        "temperature_2m_min": [18.0, 17.5],
        "precipitation_probability_max": [0, 10],
        "wind_speed_10m_max": [30.0, 25.0],
        "wind_gusts_10m_max": [50.0, 45.0],
        "wind_direction_10m_dominant": [20, 30],
    },
}

MARINE_PAYLOAD: dict = {
    "current": {
        "time": "2026-11-26T12:15",
        "interval": 900,
        "sea_level_height_msl": 0.35,
        "sea_surface_temperature": 21.5,
    },
    "hourly": {
        "time": ["2026-11-26T00:00", "2026-11-26T01:00"],
        "sea_level_height_msl": [0.2, 0.3],
        "sea_surface_temperature": [21.0, 21.2],
    },
}


# ---------------------------------------------------------------------------
# direction()
# ---------------------------------------------------------------------------


class TestDirection:
    def test_north(self):
        assert mod.direction(0) == "N"

    def test_north_wrapped(self):
        assert mod.direction(360) == "N"

    def test_northeast(self):
        assert mod.direction(45) == "NE"

    def test_south(self):
        assert mod.direction(180) == "S"

    def test_west(self):
        assert mod.direction(270) == "O"

    def test_boundary_rounding(self):
        # 11° rounds to 0 (N), 12° rounds to 1 (NNE)
        assert mod.direction(11) == "N"
        assert mod.direction(12) == "NNE"


# ---------------------------------------------------------------------------
# beaufort()
# ---------------------------------------------------------------------------


class TestBeaufort:
    def test_calm(self):
        scale, name = mod.beaufort(0)
        assert scale == 0
        assert "Calma" in name

    def test_force_6(self):
        scale, _ = mod.beaufort(40)
        assert scale == 6

    def test_hurricane(self):
        scale, name = mod.beaufort(200)
        assert scale == 12
        assert "huracanado" in name.lower()

    def test_boundary_values(self):
        # Speed exactly at a boundary belongs to the next band
        scale_at_boundary, _ = mod.beaufort(5)
        scale_just_below, _ = mod.beaufort(4)
        assert scale_at_boundary > scale_just_below


# ---------------------------------------------------------------------------
# text_updates() — the main data-to-HTML mapping function
# ---------------------------------------------------------------------------


class TestTextUpdates:
    def test_returns_two_dicts(self):
        ids, descs = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        assert isinstance(ids, dict)
        assert isinstance(descs, dict)

    def test_ids_are_non_empty_strings(self):
        ids, _ = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        assert ids
        for key, value in ids.items():
            assert isinstance(key, str) and key
            assert isinstance(value, str) and value, f"Empty value for id '{key}'"

    def test_expected_html_pages_in_descriptions(self):
        _, descs = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        for page in ("index.html", "tiempo.html", "viento.html", "mareas.html", "temperatura-agua.html"):
            assert page in descs, f"Missing description for {page}"

    def test_descriptions_are_non_empty(self):
        _, descs = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        for page, text in descs.items():
            assert text.strip(), f"Empty description for {page}"

    def test_temperature_appears_in_description(self):
        _, descs = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        assert "22" in descs["tiempo.html"]  # rounded from 22.4

    def test_wind_speed_appears_in_description(self):
        _, descs = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        assert "21" in descs["viento.html"]  # rounded from 21.2

    def test_unknown_weather_code_does_not_crash(self):
        """An unrecognised WMO code must fall back gracefully, not raise."""
        payload = {**FORECAST_PAYLOAD, "current": {**FORECAST_PAYLOAD["current"], "weather_code": 999}}
        ids, descs = mod.text_updates(payload, MARINE_PAYLOAD)
        assert ids
        assert descs

    def test_missing_sea_temperature_does_not_crash(self):
        marine = {**MARINE_PAYLOAD, "current": {**MARINE_PAYLOAD["current"], "sea_surface_temperature": None}}
        ids, descs = mod.text_updates(FORECAST_PAYLOAD, marine)
        assert descs["temperatura-agua.html"]

    def test_no_html_in_plain_text_ids(self):
        """Values used as plain text (not in ids that accept HTML) must not contain raw <tags>."""
        ids, _ = mod.text_updates(FORECAST_PAYLOAD, MARINE_PAYLOAD)
        plain_text_ids = {k: v for k, v in ids.items() if k not in {"tide-extremes"}}
        for key, value in plain_text_ids.items():
            assert "<script" not in value.lower(), f"Script tag in id '{key}'"


# ---------------------------------------------------------------------------
# replace_element()
# ---------------------------------------------------------------------------


class TestReplaceElement:
    def test_replaces_content_by_id(self):
        html = '<p id="weather-temp">old content</p>'
        result = mod.replace_element(html, "weather-temp", "22 °C")
        assert "22 °C" in result
        assert "old content" not in result

    def test_preserves_surrounding_html(self):
        html = '<div><p id="x">old</p><p id="y">keep</p></div>'
        result = mod.replace_element(html, "x", "new")
        assert "keep" in result
        assert '<p id="y">keep</p>' in result

    def test_does_not_replace_wrong_id(self):
        html = '<p id="foo">original</p>'
        result = mod.replace_element(html, "bar", "new")
        assert "original" in result

    def test_handles_multiline_content(self):
        html = '<div id="block">\n  old\n  multiline\n</div>'
        result = mod.replace_element(html, "block", "new")
        assert "new" in result
        assert "old" not in result

    def test_single_quotes_in_id_attribute(self):
        html = "<p id='target'>old</p>"
        result = mod.replace_element(html, "target", "new")
        assert "new" in result


# ---------------------------------------------------------------------------
# fetch_json() — network retries (mocked)
# ---------------------------------------------------------------------------


class TestFetchJson:
    def _make_urlopen_mock(self, payload: dict):
        """Return a mock that behaves like urlopen() used as a context manager,
        with the response body readable by json.load()."""
        import io
        bio = io.BytesIO(json.dumps(payload).encode())
        resp = MagicMock()
        resp.read = bio.read
        resp.readline = bio.readline
        resp.__enter__ = lambda s: s
        resp.__exit__ = MagicMock(return_value=False)
        # urlopen itself returns the context manager object
        return resp

    def test_returns_payload_on_success(self):
        resp = self._make_urlopen_mock(FORECAST_PAYLOAD)
        # The script does: from urllib.request import urlopen
        # so we patch the name in the script's own module namespace.
        with patch.object(mod, "urlopen", return_value=resp):
            result = mod.fetch_json("api.open-meteo.com", {}, retries=1)
        assert result["current"]["temperature_2m"] == 22.4

    def test_raises_after_all_retries_exhausted(self):
        from urllib.error import URLError
        with patch.object(mod, "urlopen", side_effect=URLError("timeout")):
            with patch("update_open_meteo.time.sleep"):  # don't actually wait
                with pytest.raises(RuntimeError, match="All .* attempts"):
                    mod.fetch_json("api.open-meteo.com", {}, retries=2, backoff=0)

    def test_raises_on_unexpected_response_shape(self):
        """A payload without a 'current' key must be rejected."""
        resp = self._make_urlopen_mock({"data": []})
        with patch.object(mod, "urlopen", return_value=resp):
            with pytest.raises(RuntimeError):
                mod.fetch_json("api.open-meteo.com", {}, retries=1)
