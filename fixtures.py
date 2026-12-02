"""Independent log parser fixtures for awesome-agent-bounties #265.

Provides safe, non-destructive test fixtures for parsing Python log lines
without executing or evaluating user-controlled input.
"""

import re
from typing import List, Dict, Optional

LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})\s+"
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+"
    r"(?P<message>.*)$"
)


def parse_log_line(line: str) -> Optional[Dict[str, str]]:
    """Parse a single log line into a dict. Returns None if malformed."""
    match = LOG_PATTERN.match(line.strip())
    if not match:
        return None
    return match.groupdict()


def parse_log_lines(lines: List[str]) -> List[Dict[str, str]]:
    """Parse multiple log lines, skipping malformed ones safely."""
    results: List[Dict[str, str]] = []
    for line in lines:
        parsed = parse_log_line(line)
        if parsed:
            results.append(parsed)
    return results
