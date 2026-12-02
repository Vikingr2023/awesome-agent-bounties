"""Tests for log parser fixtures (issue #265)."""

from fixtures import parse_log_line, parse_log_lines


def test_parse_valid_log_line():
    line = "2024-01-01T12:00:00 INFO User logged in"
    result = parse_log_line(line)
    assert result is not None
    assert result["timestamp"] == "2024-01-01T12:00:00"
    assert result["level"] == "INFO"
    assert result["message"] == "User logged in"


def test_parse_malformed_line_returns_none():
    assert parse_log_line("not a log line") is None


def test_parse_multiple_lines():
    lines = [
        "2024-01-01T12:00:00 INFO First line",
        "garbage line",
        "2024-01-01T12:01:00 ERROR Second line",
    ]
    results = parse_log_lines(lines)
    assert len(results) == 2
    assert results[0]["level"] == "INFO"
    assert results[1]["level"] == "ERROR"
