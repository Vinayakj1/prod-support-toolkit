# prod-support-toolkit

The working toolkit of an **L3 production support engineer** in banking:
how an incident gets triaged, diagnosed, mitigated and — the part most
people skip — permanently fixed.

Everything here is generic and sanitised. The sample log is a fictional
application in a fictional incident; the SQL is standard Oracle; the
runbooks name no real organisation, system, or customer.

## The L3 workflow this supports

```
TRIAGE ──► DIAGNOSE ──► MITIGATE ──► VERIFY ──► PERMANENT FIX
  │           │            │           │             │
  │      log analyser      │      same measures      └─ root cause, owner,
  │      SQL diagnostics   │         as triage           dated fix, new alert
  │           │            │
  └─ runbooks ┴────────────┴── process that survives 2 a.m.
```

Full write-up: [docs/l3-workflow.md](docs/l3-workflow.md)

## Contents

### Tools

| Tool | What it does | Run it |
|---|---|---|
| [Log analyser](tools/log-analyser/) | Python (stdlib only) CLI that summarises a log file: level counts, top error signatures (normalised so repeats group), hourly error histogram, JSON output, time-window filtering | `python3 tools/log-analyser/log_analyser.py --file tools/log-analyser/sample.log` |

The bundled `sample.log` is a synthetic Sev-2 — connection-pool exhaustion
during a payments peak — and the analyser's output tells that whole story
in one screen: 45 of 46 errors in a single hour, one dominant signature.
The analyser ships with 22 unit tests (`python3 -m unittest discover -s tests`).

### SQL diagnostics — Oracle, read-only

| Script | Answers |
|---|---|
| [01 — Long-running sessions](sql-diagnostics/01-long-running-sessions.sql) | What is running right now, and for how long? |
| [02 — Blocking locks](sql-diagnostics/02-blocking-locks.sql) | Who is the root blocker, and who are the victims? |
| [03 — Invalid objects](sql-diagnostics/03-invalid-objects.sql) | What failed to compile after the deployment, and why? |
| [04 — Tablespace usage](sql-diagnostics/04-tablespace-usage.sql) | How much space headroom is really left? |
| [05 — Top SQL by elapsed](sql-diagnostics/05-top-sql-by-elapsed.sql) | Which statements cost the database the most time? |

Every script is a `SELECT` — diagnosis gathers evidence; the fix is a
separate, approved action. See [sql-diagnostics/README.md](sql-diagnostics/README.md).

### Runbooks

| Runbook | For when |
|---|---|
| [Sev-2 incident](runbooks/sev2-incident-runbook.md) | Declaring and running a major incident: roles, first 15 minutes, comms template, closure & permanent-fix section |
| [Database slowness](runbooks/database-slowness.md) | "Everything is slow" and the database is the suspect |
| [Failed batch job](runbooks/failed-batch-job.md) | A job abends mid-run — re-run vs restart vs back-out, without double-processing |
| [Deployment rollback](runbooks/deployment-rollback.md) | The release made production worse — deciding, rolling back safely (including the database check), and verifying |

## Skills demonstrated

- **Incident management** — severity, roles, stakeholder communication, evidence discipline, closure with a permanent fix
- **Log analysis** — turning raw log volume into a failure shape (signatures, histograms, time windows)
- **Oracle diagnostics** — `V$` views, lock trees, cursor-cache analysis, tablespace capacity
- **Python tooling** — a dependency-free CLI with argument parsing, JSON output, and a real unit-test suite
- **Production judgement** — read-only diagnostics by design; mitigation vs root cause; the re-run trap in batch processing

## Author

**Vinayak Jha** — Staff Consultant, Oracle Financial Services Software.
Java backend · Oracle SQL/PLSQL · L3 production support · FLEXCUBE banking applications.

- GitHub: [github.com/Vinayakj1](https://github.com/Vinayakj1)
- LinkedIn: [linkedin.com/in/vinayak-jha](https://www.linkedin.com/in/vinayak-jha)
