# Oracle SQL Diagnostics

Five read-only diagnostic scripts for the database side of an incident.
Each file's header says what it answers, when to run it, how to read the
output, and what to be careful about — open the script, the instructions
are in it.

| # | Script | Run it when… |
|---|---|---|
| 01 | `01-long-running-sessions.sql` | "The application is slow" — find what is actually running, and for how long |
| 02 | `02-blocking-locks.sql` | Sessions pile up / transactions time out — find the root blocker, not the victims |
| 03 | `03-invalid-objects.sql` | After a deployment, or on ORA-04063/04068 errors — which PL/SQL objects are INVALID and why |
| 04 | `04-tablespace-usage.sql` | ORA-01653 "unable to extend", weekly health check, before big batch loads |
| 05 | `05-top-sql-by-elapsed.sql` | No single culprit — rank statements by total and average elapsed time |

## A sensible order during an incident

1. **01** — is anything running long, or is everything waiting?
2. **02** — if sessions are waiting on locks, who is the root blocker?
3. **05** — which statement is eating the database's time?
4. **03** — after any deployment is in the picture.
5. **04** — if errors mention extents/space, or as the weekly check that
   stops space becoming an incident at all.

## Ground rules

- **Read-only by design.** Every script here is a `SELECT`. The fix —
  killing a session, recompiling an object, adding a datafile — is a
  separate, approved action under your incident/change process. These
  scripts gather the evidence for that decision; they don't make it.
- **Permissions:** the `V$` and `DBA_` views need `SELECT_CATALOG_ROLE`
  or a DBA grant. If you only have your application schema, the `ALL_`
  variants (`ALL_OBJECTS`, `ALL_ERRORS`) still answer part of script 03.
- **Licence note:** script 05 uses `V$SQL` (no licence needed). Historical
  analysis via AWR / `DBA_HIST_*` requires the Oracle Diagnostics Pack —
  know which side of that line you're on before you query it in production.
- All scripts are generic Oracle (12c+ syntax: `FETCH FIRST`). Nothing in
  them is specific to one organisation's schema.
