"""Tests for jsonl_to_csv.py"""

import csv
import json
import sys
import os
import tempfile

# Add parent directory so we can import the script's functions
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'pvp-scraper'))

from jsonl_to_csv import get_nested, format_value


class TestGetNested:
    """Tests for get_nested utility."""

    def test_top_level_key(self):
        obj = {"name": "test"}
        assert get_nested(obj, "name") == "test"

    def test_nested_key(self):
        obj = {"address": {"city": "Rome"}}
        assert get_nested(obj, "address.city") == "Rome"

    def test_deep_nested_key(self):
        obj = {"loc": {"coords": {"lat": 41.9}}}
        assert get_nested(obj, "loc.coords.lat") == 41.9

    def test_missing_key(self):
        obj = {"a": 1}
        assert get_nested(obj, "b") is None

    def test_missing_nested_key(self):
        obj = {"a": {"b": 1}}
        assert get_nested(obj, "a.c") is None

    def test_non_dict_intermediate(self):
        obj = {"a": "string"}
        assert get_nested(obj, "a.b") is None


class TestFormatValue:
    """Tests for format_value utility."""

    def test_none(self):
        assert format_value(None) == ""

    def test_string(self):
        assert format_value("hello") == "hello"

    def test_number(self):
        assert format_value(42) == "42"

    def test_float(self):
        assert format_value(3.14) == "3.14"

    def test_list(self):
        assert format_value(["a", "b"]) == "a; b"

    def test_empty_list(self):
        assert format_value([]) == ""

    def test_bool(self):
        assert format_value(True) == "True"


class TestIntegration:
    """Integration tests using sample data."""

    def test_convert_sample_jsonl(self):
        """Test converting sample JSONL to CSV."""
        sample_data = [
            json.dumps({"_meta": True, "source": "test"}),
            json.dumps({"id": 1, "prezzoBaseAsta": 150000, "indirizzo": {"citta": "Roma", "cap": "00100"}}),
            json.dumps({"id": 2, "prezzoBaseAsta": 200000, "indirizzo": {"citta": "Milano", "cap": "20100"}}),
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False, encoding='utf-8') as f:
            f.write('\n'.join(sample_data) + '\n')
            jsonl_path = f.name

        csv_path = jsonl_path.replace('.jsonl', '.csv')

        try:
            # Run the converter
            import subprocess
            result = subprocess.run(
                [sys.executable, 'pvp-scraper/jsonl_to_csv.py', jsonl_path],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), '..')
            )

            assert result.returncode == 0, f"Script failed: {result.stderr}"

            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)

            # Header + 2 data rows
            assert len(rows) == 3
            assert 'id' in rows[0]
            assert rows[1][0] == '1'
            assert rows[2][0] == '2'
        finally:
            os.unlink(jsonl_path)
            if os.path.exists(csv_path):
                os.unlink(csv_path)

    def test_filter_option(self):
        """Test filtering rows by regex."""
        sample_data = [
            json.dumps({"_meta": True}),
            json.dumps({"id": 1, "indirizzo": {"citta": "Roma"}}),
            json.dumps({"id": 2, "indirizzo": {"citta": "Milano"}}),
        ]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False, encoding='utf-8') as f:
            f.write('\n'.join(sample_data) + '\n')
            jsonl_path = f.name

        csv_path = jsonl_path.replace('.jsonl', '.csv')

        try:
            result = subprocess.run(
                [sys.executable, 'pvp-scraper/jsonl_to_csv.py', jsonl_path, '-f', 'Roma'],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), '..')
            )

            assert result.returncode == 0
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)

            # Header + 1 matching row
            assert len(rows) == 2
            assert 'Roma' in rows[1][0]
        finally:
            os.unlink(jsonl_path)
            if os.path.exists(csv_path):
                os.unlink(csv_path)
