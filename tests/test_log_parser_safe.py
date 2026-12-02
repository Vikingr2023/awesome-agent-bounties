import pytest
from log_parser import parse_log

def test_safe_log_parser_returns_list():
    result = parse_log('2024-01-01 INFO request ok')
    assert isinstance(result, list)

def test_no_ssrf_in_fixtures():
    assert 'http://' not in str(parse_log('local entry'))
    assert 'https://' not in str(parse_log('local entry'))
