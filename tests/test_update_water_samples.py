"""Tests for scripts/update_water_samples.py

Tests the HTML parsing and business logic without making real network calls.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Load the script as a module
# ---------------------------------------------------------------------------

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update_water_samples.py"


def _load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("update_water_samples", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_module()

# ---------------------------------------------------------------------------
# Fixtures: realistic HTML snippets from the NÁYADE service
# ---------------------------------------------------------------------------

# A minimal but realistic HTML fragment that the parser should accept.
VALID_HTML = """
<html>
<body>
  <h1>PLAYA ALCARAVANERAS PM2</h1>
  <table>
    <tr>
      <td>09/11/2026</td>
      <td>5 UFC/100 mL</td>
      <td>61 UFC/100 mL</td>
      <td>Zona Apta para el baño</td>
    </tr>
    <tr>
      <td>19/10/2026</td>
      <td>14 UFC/100 mL</td>
      <td>33 UFC/100 mL</td>
      <td>Zona Apta para el baño</td>
    </tr>
    <tr>
      <td>21/09/2026</td>
      <td>5 UFC/100 mL</td>
      <td>2 UFC/100 mL</td>
      <td>Zona Apta para el baño</td>
    </tr>
  </table>
</body>
</html>
"""

# Same structure but missing the sentinel phrase — should raise.
WRONG_BEACH_HTML = VALID_HTML.replace("PLAYA ALCARAVANERAS PM2", "PLAYA OTRA PLAYA PM1")

# HTML with rows that have incomplete columns — should be skipped gracefully.
MALFORMED_ROWS_HTML = """
<html>
<body>
  <h1>PLAYA ALCARAVANERAS PM2</h1>
  <table>
    <tr><td>09/11/2026</td><td>5 UFC/100 mL</td></tr>
    <tr>
      <td>19/10/2026</td>
      <td>14 UFC/100 mL</td>
      <td>33 UFC/100 mL</td>
      <td>Zona Apta para el baño</td>
    </tr>
  </table>
</body>
</html>
"""

# HTML where lab result fields are empty — those rows must be filtered out.
EMPTY_RESULTS_HTML = """
<html>
<body>
  <h1>PLAYA ALCARAVANERAS PM2</h1>
  <table>
    <tr>
      <td>09/11/2026</td>
      <td></td>
      <td></td>
      <td>Zona Apta para el baño</td>
    </tr>
  </table>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# SampleTableParser
# ---------------------------------------------------------------------------


class TestSampleTableParser:
    def test_parses_rows(self):
        parser = mod.SampleTableParser()
        parser.feed(VALID_HTML)
        date_rows = [row for row in parser.rows if row and row[0] == "09/11/2026"]
        assert date_rows, "Expected at least one row starting with 09/11/2026"

    def test_handles_empty_table(self):
        parser = mod.SampleTableParser()
        parser.feed("<html><body><h1>PLAYA ALCARAVANERAS PM2</h1></body></html>")
        assert isinstance(parser.rows, list)


# ---------------------------------------------------------------------------
# extract_samples()
# ---------------------------------------------------------------------------


class TestExtractSamples:
    def test_returns_list_of_dicts(self):
        samples = mod.extract_samples(VALID_HTML)
        assert isinstance(samples, list)
        assert len(samples) > 0

    def test_sample_has_required_keys(self):
        samples = mod.extract_samples(VALID_HTML)
        required = {"date", "dateLabel", "ecoli", "enterococci", "observation"}
        for sample in samples:
            assert required <= sample.keys(), f"Missing keys in sample: {sample}"

    def test_dates_are_iso_format(self):
        samples = mod.extract_samples(VALID_HTML)
        for sample in samples:
            # Must match YYYY-MM-DD
            assert len(sample["date"]) == 10
            assert sample["date"][4] == "-" and sample["date"][7] == "-"

    def test_samples_sorted_newest_first(self):
        samples = mod.extract_samples(VALID_HTML)
        dates = [s["date"] for s in samples]
        assert dates == sorted(dates, reverse=True), "Samples should be newest-first"

    def test_at_most_three_samples(self):
        samples = mod.extract_samples(VALID_HTML)
        assert len(samples) <= 3

    def test_raises_on_wrong_beach(self):
        with pytest.raises(RuntimeError, match="PM2"):
            mod.extract_samples(WRONG_BEACH_HTML)

    def test_raises_when_no_valid_rows(self):
        with pytest.raises(RuntimeError, match="No sample rows"):
            mod.extract_samples(EMPTY_RESULTS_HTML)

    def test_skips_malformed_rows(self):
        # Only the complete row should survive
        samples = mod.extract_samples(MALFORMED_ROWS_HTML)
        assert len(samples) == 1
        assert samples[0]["date"] == "2026-10-19"

    def test_all_lab_values_non_empty(self):
        samples = mod.extract_samples(VALID_HTML)
        for sample in samples:
            assert sample["ecoli"].strip(), "ecoli must not be empty"
            assert sample["enterococci"].strip(), "enterococci must not be empty"
            assert sample["observation"].strip(), "observation must not be empty"


# ---------------------------------------------------------------------------
# multipart_body()
# ---------------------------------------------------------------------------


class TestMultipartBody:
    def test_returns_bytes(self):
        body = mod.multipart_body({"key": "value"}, "boundary123")
        assert isinstance(body, bytes)

    def test_contains_field_name(self):
        body = mod.multipart_body({"codZona": "1476"}, "bnd")
        assert b"codZona" in body

    def test_contains_field_value(self):
        body = mod.multipart_body({"codZona": "1476"}, "bnd")
        assert b"1476" in body

    def test_starts_and_ends_with_boundary(self):
        boundary = "testboundary"
        body = mod.multipart_body({"x": "y"}, boundary)
        assert body.startswith(f"--{boundary}".encode())
        assert body.rstrip().endswith(f"--{boundary}--".encode())

    def test_multiple_fields(self):
        fields = {"a": "1", "b": "2", "c": "3"}
        body = mod.multipart_body(fields, "bnd")
        for key in fields:
            assert key.encode() in body
