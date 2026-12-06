# Runbook: Failed Batch Job

**Symptom:** a scheduled job (EOD processing, statement generation,
interest calculation, interface file load, reconciliation) failed, abended,
or is running far beyond its window.

## 1. Stabilise first

- [ ] **Do not just re-run it.** First find out where it stopped and what
      it already committed — a blind re-run is how accounts get credited twice.
- [ ] Stop/pause the scheduler chain downstream of the failed job so
      dependent jobs don't run against half-processed data.
- [ ] Note: job name, run ID, start time, failure time, step that failed,
      error code (keep the exact ORA-/app error text).

## 2. Diagnose

- [ ] Job log: last successful step, first real error (scroll past the
      cascade — the first error is the cause, the rest are consequences).
- [ ] Was the input complete? (interface file arrived, correct date,
      expected record count, control totals match)
- [ ] Database side, if the error is database-shaped:
      `../sql-diagnostics/02-blocking-locks.sql` (blocked by whom?),
      `04-tablespace-usage.sql` (ORA-01653 family),
      `03-invalid-objects.sql` (failed after a deployment?)
- [ ] Data problem or code problem? One bad record (isolate it: which key?)
      vs every record failing the same way (systemic).

## 3. Decide: re-run, restart-from-step, or back out

| Situation | Action |
|---|---|
| Failed before any commit / job is idempotent by design | Fix cause, re-run whole job |
| Committed per step, restart supported | Fix cause, restart from failed step |
| Partially committed, no restart support | **Back-out plan first** (compensating entries / restore from the job's own control tables), approved by business + lead — then re-run |
| Bad input file | Get a corrected file from the source team; never hand-edit production input data without a recorded approval |

- [ ] Record the decision and its approver in the incident/change ticket
      **before** executing it.

## 4. Execute and reconcile

- [ ] Run under monitoring — watch the step that failed, don't walk away
- [ ] After success: reconcile control totals (records in / processed /
      rejected), compare against a normal day's run
- [ ] Release the downstream chain; confirm dependent jobs complete
- [ ] Business sign-off that outputs (statements, files, postings) are correct

## 5. Permanent-fix prompts

- Same job, same failure before? → the fix is in the job (input validation,
  restartability, alerting on the *first* error), not in running this
  runbook faster
- Failure detected by a user, not by monitoring? → raise the alerting gap
- Manual step that only one person knows? → document it here, today
