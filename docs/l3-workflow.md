# How an L3 Engineer Works an Incident

L1 watches and routes. L2 follows the script for known problems. **L3 is
where a problem goes when it isn't in the script** — the job is to turn an
unknown failure into a known one, fix the service, and then make sure this
exact failure gets cheaper every time it tries to happen again.

## The workflow

### 1. Triage — what is failing, for whom, since when?
Impact before technology. One sentence in the ticket: the function, the
affected users, the start time. Severity is a business judgement with
technical input, not the other way round.

*Repo fit:* `runbooks/sev2-incident-runbook.md` (roles, first 15 minutes).

### 2. Shape the failure — one problem or many?
Raw logs lie by volume: 46 errors can be one root cause wearing 46
costumes. Group first, read second. When did it start? What does the
error histogram say — spike, cliff, or slow creep? A cliff has a cause
with a timestamp: a deployment, a job, a change.

*Repo fit:* `tools/log-analyser/` — level counts, normalised error
signatures, hourly histogram, `--since/--until` to isolate the window.

### 3. Diagnose — hypothesis, evidence, repeat
Write the hypothesis down *before* testing it; otherwise every result
looks like confirmation. Work from the symptom toward the layer that can
actually explain it: application → pool/threads → database session →
lock → statement → plan. Change one variable at a time.

*Repo fit:* `sql-diagnostics/` — 01 (what's running), 02 (who's blocking),
05 (which SQL costs the time), 03 (invalid objects after a change),
04 (space).

### 4. Mitigate — restore service with the safest reversible step
Mitigation is not the fix, and confusing the two is how incidents recur.
Pause the offending job, roll back the release, drain and refill a clean
pool — whatever restores service with the least irreversible change.
Every production action gets a name and an approver in the ticket.

*Repo fit:* `runbooks/database-slowness.md`, `failed-batch-job.md`
(re-run vs restart vs back-out), `deployment-rollback.md`.

### 5. Verify — prove recovery, don't vibe it
Same measurement as step 2, recovery window vs incident window. Error
signature back to baseline, business function tested end to end, and a
soak period before anyone says "resolved".

### 6. Permanent fix — the step that separates L3 from firefighting
The incident ticket closes with: root cause (a mechanism, not a mood),
why detection was late, the permanent fix with an owner and a date, and
the runbook or alert that this incident just earned. If the same incident
can recur at the same cost, the work isn't finished — it's scheduled.

## The principle underneath all of it

**Evidence before action, mitigation before root cause, and a permanent
fix before closure.** Everything in this repository exists to make one of
those three cheaper: the analyser makes evidence take ninety seconds,
the diagnostics make the database answer in one query instead of five,
and the runbooks make the process survive stress, tiredness, and a
handover at 2 a.m.
