# Log Analyser

A first-pass triage tool for application logs. When an incident starts, the
first question is never "read 40,000 lines" — it is **what is failing, how
often, and since when?** This tool answers that in seconds.

Python 3, standard library only. Nothing to install.

## What it reports

- Total lines, parsed entries, and unparsed lines (stack-trace continuations etc.)
- Counts by level (INFO / WARN / ERROR …)
- **Top error signatures** — error messages normalised so repeats group
  together: timestamps, UUIDs, `key=value` IDs, alphanumeric reference codes
  (`TXN379766`) and numbers are replaced with `#`, so 29 copies of the same
  pool-exhaustion error count as one signature with count 29, not 29 rows
- First and last timestamp in the (filtered) window
- An hourly error histogram — bars are scaled relative to the peak hour, so
  you can see *when* the failure started and whether it is recovering

## Usage

```bash
python3 log_analyser.py --file sample.log
python3 log_analyser.py --file app.log --top 5
python3 log_analyser.py --file app.log --since 2026-11-14T09:00:00 --until 2026-11-14T10:00:00
python3 log_analyser.py --file app.log --json > summary.json
```

| Flag | Meaning |
|---|---|
| `--file` | Log file to analyse (**required**) |
| `--top N` | How many error signatures to show (default 10) |
| `--since` / `--until` | ISO time window, e.g. `2026-11-14T09:00:00` — use it to isolate the incident window from a full day's log |
| `--json` | Machine-readable output for pasting into an incident ticket or piping into another tool |

Expected line format:

```
2026-11-14T09:15:23.123 ERROR [thread] com.example.Logger - message
```

## Example: the bundled sample log

`sample.log` is **entirely synthetic** — a fictional banking application
during a fictional Sev-2: a long-running report job blocks sessions, the
connection pool drains, and payment errors spike for ~35 minutes before the
blocker is paused and the pool recovers.

```bash
python3 log_analyser.py --file sample.log --top 5
```

Real output:

```
Log analysis
============
Total lines     : 127
Parsed entries  : 123
Unparsed lines  : 4  (e.g. stack-trace continuations)
First timestamp : 2026-11-14T08:31:00
Last timestamp  : 2026-11-14T10:30:00

Counts by level
---------------
INFO   63
ERROR  46
WARN   14

Top error signatures (normalised)
---------------------------------
   29  Unable to acquire JDBC Connection after waiting # ms; pool exhausted active=# idle=# waiting=# requestId=#
       e.g. Unable to acquire JDBC Connection after waiting 26673 ms; pool exhausted active=50 idle=0 waiting=31 requestId=850981
   10  Transfer TXN# timed out after # ms waiting for database connection accountId=#
       e.g. Transfer TXN379766 timed out after 30000 ms waiting for database connection accountId=31367172
    6  Transfer failed for accountId=# amount # reason=CONNECTION_UNAVAILABLE
       e.g. Transfer failed for accountId=93131979 amount 2786.00 reason=CONNECTION_UNAVAILABLE
    1  Transfer failed for accountId=# amount # reason=INSUFFICIENT_FUNDS
       e.g. Transfer failed for accountId=89442503 amount 677.00 reason=INSUFFICIENT_FUNDS

Hourly error histogram
----------------------
2026-11-14 09:00  ######################################## 45
2026-11-14 10:00  # 1
```

Reading it like an L3 engineer: 45 of 46 errors sit in a single hour, and
the dominant signature is pool exhaustion — so this is not 46 separate bugs,
it is one resource problem with a start time. That points you at the
database (see `../../sql-diagnostics/02-blocking-locks.sql`), not at the
payment code. The single `INSUFFICIENT_FUNDS` error in the recovery hour is
ordinary business traffic, not part of the incident.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

22 tests covering signature normalisation, level counting, timestamp
parsing, the hourly histogram, and `--since`/`--until` filtering.

## Limitations (honest ones)

- One entry per line; multi-line entries are only counted via their first
  line (continuations show up as unparsed).
- Timestamps are compared as naive wall-clock time — don't mix logs from
  servers in different time zones without normalising them first.
- It's a triage summary, not a log platform: for searching and alerting,
  use your ELK / Splunk / CloudWatch — and use this when you have a file
  and ninety seconds.
