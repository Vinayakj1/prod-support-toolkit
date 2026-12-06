# Runbook: Database Slowness

**Symptom:** application slow or timing out, users reporting spinning
screens, batch overrunning — and the database is the suspect.

## 1. Confirm it really is the database (5 minutes)

- [ ] Application side: are app servers healthy (CPU, threads, GC)? Are
      errors database-shaped (connection waits, SQL timeouts) or not?
      Run the log analyser on the last hour — note the top signature.
- [ ] If the top signature is *connection pool exhaustion*, the pool is the
      **victim**: something is holding connections. Go to step 2.
- [ ] Check whether it started suddenly (→ change, lock, runaway job) or
      crept up (→ growth, statistics, tablespace).

## 2. Diagnose (scripts in `../sql-diagnostics/`)

- [ ] `01-long-running-sessions.sql` — what is running, for how long?
      One session far ahead of the rest = prime suspect.
- [ ] `02-blocking-locks.sql` — is there a root blocker? Note its program /
      machine: a batch job, a reporting tool, and a forgotten SQL session
      need three different conversations.
- [ ] `05-top-sql-by-elapsed.sql` — which statement eats the time?
      Total elapsed = system pain; avg per execution = user pain.
- [ ] `04-tablespace-usage.sql` — if any error mentions extents or the
      slowness came with write failures.
- [ ] For the suspect SQL_ID: get the plan
      (`DBMS_XPLAN.DISPLAY_CURSOR`) — full scan where an index was
      expected? Conversion function on the column? Statistics stale?

## 3. Mitigate (safest reversible step first)

In rough order of preference — all under incident-lead approval:

- [ ] Pause/stop the offending batch or report job if it is the blocker
- [ ] Ask the owning team to commit/rollback the blocking session;
      DBA kill-session only per process, with approval recorded
- [ ] If one bad plan appeared after a change: gather stats / use the
      approved plan-management route — do **not** improvise hints in prod
- [ ] Restarting the app to drain a sick pool buys time only if the cause
      is already removed — otherwise it refills and dies again

## 4. Verify recovery

- [ ] Error signature count in the log returns to baseline (re-run the
      analyser on the recovery window and compare)
- [ ] Pool metrics normal, no new blocking chains for 15–30 minutes
- [ ] Business confirms the affected function works end to end

## 5. Permanent-fix prompts

- Missing index / bad plan → raise the tuning change with before/after plans
- Row-by-row application pattern → code fix (bulk processing)
- Recurring blocker from the same job → schedule change, job redesign, or a
  lock-timeout guard, owned and dated in the incident ticket
- Detection: would an alert on pool-wait or blocking-chain length have
  paged us sooner? If yes, raise it.
