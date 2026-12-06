"""Unit tests for log_analyser.py — run with plain unittest:

    cd tools/log-analyser
    python3 -m unittest discover -s tests -v
"""
import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from log_analyser import analyse, normalise_signature, parse_line, parse_timestamp


def line(ts, level, msg):
    return f"{ts} {level} [thread-1] c.v.bank.Service - {msg}"


SAMPLE = [
    line("2026-11-14T09:00:01.000", "INFO", "Transfer TXN111111 completed accountId=10000001 amount 500.00"),
    line("2026-11-14T09:05:01.000", "ERROR", "Transfer failed for accountId=10000002 amount 750.00 reason=X"),
    line("2026-11-14T09:06:01.000", "ERROR", "Transfer failed for accountId=20000099 amount 12.50 reason=X"),
    line("2026-11-14T09:07:01.000", "WARN", "Connection pool wait: active=49 waiting=3"),
    line("2026-11-14T10:00:01.000", "ERROR", "Transfer TXN222222 timed out after 30000 ms accountId=10000001"),
    line("2026-11-14T10:01:01.000", "ERROR", "Transfer TXN333333 timed out after 30000 ms accountId=10000007"),
    "\tat some.stack.Frame(File.java:42)  [continuation line]",
    "",
]


class TestNormaliseSignature(unittest.TestCase):
    def test_numbers_and_amounts_are_stripped(self):
        self.assertEqual(
            normalise_signature("Transfer failed for accountId=99887766 amount 1500.00"),
            "Transfer failed for accountId=# amount #",
        )

    def test_same_failure_groups_together(self):
        a = normalise_signature("Transfer failed for accountId=111 amount 10.00 reason=X")
        b = normalise_signature("Transfer failed for accountId=999 amount 88.25 reason=X")
        self.assertEqual(a, b)

    def test_alphanumeric_reference_codes_are_stripped(self):
        a = normalise_signature("Transfer TXN379766 timed out after 30000 ms")
        b = normalise_signature("Transfer TXN593554 timed out after 30000 ms")
        self.assertEqual(a, b)
        self.assertEqual(a, "Transfer TXN# timed out after # ms")

    def test_uuid_is_stripped(self):
        self.assertEqual(
            normalise_signature("Request 123e4567-e89b-12d3-a456-426614174000 failed"),
            "Request # failed",
        )

    def test_quoted_values_are_stripped(self):
        self.assertEqual(
            normalise_signature("Customer 'Asha Verma' not found"),
            "Customer '#' not found",
        )

    def test_different_failures_stay_separate(self):
        a = normalise_signature("Connection refused to host")
        b = normalise_signature("Insufficient funds for transfer")
        self.assertNotEqual(a, b)


class TestParseLine(unittest.TestCase):
    def test_parses_standard_line(self):
        entry = parse_line(line("2026-11-14T09:15:23.123", "ERROR", "Boom happened"))
        self.assertIsNotNone(entry)
        self.assertEqual(entry["level"], "ERROR")
        self.assertEqual(entry["message"], "Boom happened")
        self.assertEqual(entry["timestamp"], datetime(2026, 11, 14, 9, 15, 23, 123000))

    def test_warning_alias_normalised_to_warn(self):
        entry = parse_line(line("2026-11-14T09:15:23", "WARNING", "Careful"))
        self.assertEqual(entry["level"], "WARN")

    def test_stack_trace_line_is_unparsed(self):
        self.assertIsNone(parse_line("\tat com.example.Foo.bar(Foo.java:42)"))

    def test_garbage_line_is_unparsed(self):
        self.assertIsNone(parse_line("this is not a log line"))


class TestParseTimestamp(unittest.TestCase):
    def test_iso_with_millis(self):
        self.assertEqual(parse_timestamp("2026-11-14T09:00:00.500"),
                         datetime(2026, 11, 14, 9, 0, 0, 500000))

    def test_space_separator(self):
        self.assertEqual(parse_timestamp("2026-11-14 09:00:00"),
                         datetime(2026, 11, 14, 9, 0, 0))

    def test_invalid_returns_none(self):
        self.assertIsNone(parse_timestamp("not-a-time"))


class TestAnalyse(unittest.TestCase):
    def test_level_counting(self):
        result = analyse(SAMPLE)
        self.assertEqual(result["level_counts"], {"ERROR": 4, "INFO": 1, "WARN": 1})
        self.assertEqual(result["parsed_entries"], 6)

    def test_unparsed_and_total_counts(self):
        result = analyse(SAMPLE)
        self.assertEqual(result["total_lines"], 7)  # blank line ignored
        self.assertEqual(result["unparsed_lines"], 1)

    def test_error_signatures_group_and_rank(self):
        result = analyse(SAMPLE)
        top = result["top_error_signatures"]
        self.assertEqual(top[0]["count"], 2)
        self.assertEqual(top[0]["signature"],
                         "Transfer failed for accountId=# amount # reason=X")
        self.assertEqual(top[1]["count"], 2)
        self.assertTrue(top[1]["signature"].startswith("Transfer TXN# timed out"))

    def test_first_and_last_timestamps(self):
        result = analyse(SAMPLE)
        self.assertEqual(result["first_timestamp"], "2026-11-14T09:00:01")
        self.assertEqual(result["last_timestamp"], "2026-11-14T10:01:01")

    def test_hourly_histogram(self):
        result = analyse(SAMPLE)
        hist = {item["hour"]: item["errors"] for item in result["hourly_error_histogram"]}
        self.assertEqual(hist, {"2026-11-14 09:00": 2, "2026-11-14 10:00": 2})

    def test_top_n_limits_signatures(self):
        result = analyse(SAMPLE, top_n=1)
        self.assertEqual(len(result["top_error_signatures"]), 1)

    def test_since_until_filter(self):
        result = analyse(
            SAMPLE,
            since=datetime(2026, 11, 14, 9, 30, 0),
            until=datetime(2026, 11, 14, 10, 30, 0),
        )
        self.assertEqual(result["level_counts"], {"ERROR": 2})
        self.assertEqual(result["parsed_entries"], 2)
        # Unparsed counting is about parseability, not the time window.
        self.assertEqual(result["unparsed_lines"], 1)
        self.assertEqual(result["first_timestamp"], "2026-11-14T10:00:01")

    def test_since_only_filter(self):
        result = analyse(SAMPLE, since=datetime(2026, 11, 14, 10, 0, 0))
        self.assertEqual(result["parsed_entries"], 2)

    def test_empty_input(self):
        result = analyse([])
        self.assertEqual(result["total_lines"], 0)
        self.assertEqual(result["top_error_signatures"], [])
        self.assertIsNone(result["first_timestamp"])


if __name__ == "__main__":
    unittest.main()
