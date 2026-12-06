#!/usr/bin/env python3
"""
log_analyser.py — a first-pass triage tool for application log files.

Reads a log file and reports:
  * total lines (and how many were parseable log entries)
  * counts by level (INFO / WARN / ERROR / other)
  * top error signatures — messages normalised so repeats group together
    (timestamps, UUIDs, request/transaction IDs and numbers are stripped)
  * first and last timestamp seen
  * an hourly error histogram (text bars)

Expected line format (one entry per line):

    2026-11-14T09:15:23.123 ERROR [http-nio-8080-exec-4] c.v.bank.PaymentService - message...

Lines that do not match are counted as "unparsed" and skipped for level and
timestamp statistics (stack-trace continuation lines land here, which is
fine for a triage summary).

Usage:
    python3 log_analyser.py --file sample.log
    python3 log_analyser.py --file app.log --top 5 --json
    python3 log_analyser.py --file app.log --since 2026-11-14T09:00:00 --until 2026-11-14T10:00:00

Standard library only. No dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime

# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
    r"\s+(?P<level>TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|SEVERE)\b"
    r"\s*(?P<rest>.*)$"
)

LEVEL_ALIASES = {"WARNING": "WARN", "SEVERE": "ERROR"}


def parse_timestamp(raw: str) -> datetime | None:
    """Parse an ISO-ish timestamp into a naive datetime (for comparison)."""
    text = raw.strip().replace(" ", "T", 1)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    # Compare on naive wall-clock time; drop tz info if present.
    return dt.replace(tzinfo=None)


def parse_line(line: str) -> dict | None:
    """Return {'timestamp': datetime, 'level': str, 'message': str} or None."""
    match = LINE_RE.match(line.rstrip("\n"))
    if not match:
        return None
    ts = parse_timestamp(match.group("ts"))
    if ts is None:
        return None
    level = LEVEL_ALIASES.get(match.group("level"), match.group("level"))
    rest = match.group("rest")
    # The message is what follows the " - " separator after [thread] logger,
    # if that shape is present; otherwise the whole remainder is the message.
    if " - " in rest:
        message = rest.split(" - ", 1)[1]
    else:
        message = rest
    return {"timestamp": ts, "level": level, "message": message.strip()}


# --------------------------------------------------------------------------
# Signature normalisation
# --------------------------------------------------------------------------

_UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
_HEX_ID_RE = re.compile(r"\b[0-9a-fA-F]{8,}\b")
# key=value style identifiers: txnId=12345, req_id: abc-123, accountId=99887766
_KV_ID_RE = re.compile(r"\b([A-Za-z_]*(?:id|ref|no|num)[A-Za-z_]*\s*[:=]\s*)\S+", re.IGNORECASE)
# alphanumeric reference codes: TXN379766, INC0099887, SEV2-2026-114 style tokens
_ALNUM_ID_RE = re.compile(r"\b([A-Za-z]{2,})\d{2,}\b")
_QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
_NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)*\b")
_WS_RE = re.compile(r"\s+")


def normalise_signature(message: str) -> str:
    """
    Reduce a log message to a stable signature so repeated occurrences of
    the same failure group together despite differing IDs and numbers.

    >>> normalise_signature("Transfer failed for accountId=99887766 amount 1500.00")
    'Transfer failed for accountId=# amount #'
    """
    text = _UUID_RE.sub("#", message)
    text = _KV_ID_RE.sub(r"\1#", text)
    text = _ALNUM_ID_RE.sub(r"\1#", text)
    text = _HEX_ID_RE.sub("#", text)
    text = _QUOTED_RE.sub("'#'", text)
    text = _NUMBER_RE.sub("#", text)
    text = _WS_RE.sub(" ", text).strip()
    return text


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------


def analyse(lines, top_n: int = 10, since: datetime | None = None,
            until: datetime | None = None) -> dict:
    """Analyse an iterable of raw log lines and return a result dict."""
    total_lines = 0
    parsed = 0
    unparsed = 0
    level_counts: Counter = Counter()
    error_signatures: Counter = Counter()
    error_examples: dict[str, str] = {}
    hourly_errors: Counter = Counter()
    first_ts: datetime | None = None
    last_ts: datetime | None = None

    for line in lines:
        if not line.strip():
            continue
        total_lines += 1
        entry = parse_line(line)
        if entry is None:
            unparsed += 1
            continue
        ts = entry["timestamp"]
        if since is not None and ts < since:
            continue
        if until is not None and ts > until:
            continue
        parsed += 1
        level_counts[entry["level"]] += 1
        if first_ts is None or ts < first_ts:
            first_ts = ts
        if last_ts is None or ts > last_ts:
            last_ts = ts
        if entry["level"] == "ERROR":
            signature = normalise_signature(entry["message"])
            error_signatures[signature] += 1
            error_examples.setdefault(signature, entry["message"])
            hourly_errors[ts.strftime("%Y-%m-%d %H:00")] += 1

    return {
        "total_lines": total_lines,
        "parsed_entries": parsed,
        "unparsed_lines": unparsed,
        "level_counts": dict(level_counts.most_common()),
        "first_timestamp": first_ts.isoformat(timespec="seconds") if first_ts else None,
        "last_timestamp": last_ts.isoformat(timespec="seconds") if last_ts else None,
        "top_error_signatures": [
            {"count": count, "signature": sig, "example": error_examples[sig]}
            for sig, count in error_signatures.most_common(top_n)
        ],
        "hourly_error_histogram": [
            {"hour": hour, "errors": hourly_errors[hour]}
            for hour in sorted(hourly_errors)
        ],
    }


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------


def render_text(result: dict) -> str:
    out = []
    out.append("Log analysis")
    out.append("============")
    out.append(f"Total lines     : {result['total_lines']}")
    out.append(f"Parsed entries  : {result['parsed_entries']}")
    out.append(f"Unparsed lines  : {result['unparsed_lines']}  (e.g. stack-trace continuations)")
    out.append(f"First timestamp : {result['first_timestamp']}")
    out.append(f"Last timestamp  : {result['last_timestamp']}")
    out.append("")
    out.append("Counts by level")
    out.append("---------------")
    if result["level_counts"]:
        width = max(len(level) for level in result["level_counts"])
        for level, count in result["level_counts"].items():
            out.append(f"{level:<{width}}  {count}")
    else:
        out.append("(none)")
    out.append("")
    out.append("Top error signatures (normalised)")
    out.append("---------------------------------")
    if result["top_error_signatures"]:
        for item in result["top_error_signatures"]:
            out.append(f"{item['count']:>5}  {item['signature']}")
            out.append(f"       e.g. {item['example']}")
    else:
        out.append("(no ERROR entries)")
    out.append("")
    out.append("Hourly error histogram")
    out.append("----------------------")
    if result["hourly_error_histogram"]:
        peak = max(item["errors"] for item in result["hourly_error_histogram"])
        for item in result["hourly_error_histogram"]:
            bar_len = max(1, round(40 * item["errors"] / peak)) if peak else 0
            out.append(f"{item['hour']}  {'#' * bar_len} {item['errors']}")
    else:
        out.append("(no ERROR entries)")
    return "\n".join(out)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Summarise an application log file for incident triage."
    )
    parser.add_argument("--file", required=True, help="Path to the log file to analyse")
    parser.add_argument("--top", type=int, default=10,
                        help="How many error signatures to show (default: 10)")
    parser.add_argument("--since", default=None,
                        help="Only include entries at/after this ISO time, e.g. 2026-11-14T09:00:00")
    parser.add_argument("--until", default=None,
                        help="Only include entries at/before this ISO time, e.g. 2026-11-14T10:00:00")
    parser.add_argument("--json", action="store_true",
                        help="Emit machine-readable JSON instead of text")
    args = parser.parse_args(argv)

    since = parse_timestamp(args.since) if args.since else None
    until = parse_timestamp(args.until) if args.until else None
    if args.since and since is None:
        parser.error(f"--since is not a valid ISO time: {args.since}")
    if args.until and until is None:
        parser.error(f"--until is not a valid ISO time: {args.until}")

    try:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
        return 2

    result = analyse(lines, top_n=args.top, since=since, until=until)
    result["file"] = args.file

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(render_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
