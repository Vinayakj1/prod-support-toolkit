# Runbook: Deployment Rollback

**Use when:** a release has gone in and production is worse than before it
— errors up, a function broken, or data being written wrongly. Rolling
back is a legitimate engineering decision, not an admission of defeat:
the goal is a working service, then a understood failure.

## 1. Decide (incident lead + release owner, minutes not hours)

Rollback is usually right when **any** of these hold:

- [ ] A critical function is down/degraded and no fix is identified
- [ ] Data is being written incorrectly (forward-fixing risks compounding it)
- [ ] The failure is in the new code/config and the previous version was healthy

Forward-fix instead only if the fix is small, understood, tested, and
faster than the rollback — and say so explicitly in the ticket.

## 2. Before you touch anything

- [ ] Snapshot the evidence: log analyser summary for the post-release
      window, top error signatures, example failed transactions
- [ ] Record the exact deployed version/build and the version you're
      returning to
- [ ] **Database changes check — the step everyone forgets:**
      - Did the release run DDL / data migration? Is it reversible?
      - Has the new version already written data the old version can't read?
      - If either answer is bad, rollback becomes a coordinated
        app + DB restore plan — escalate, don't improvise
- [ ] Run `../sql-diagnostics/03-invalid-objects.sql` — invalid objects
      after deployment often explain "everything broke at once"

## 3. Roll back

- [ ] Announce in the incident channel: rollback starting, ETA, expected
      brief interruption (if any)
- [ ] Deploy the previous known-good build via the normal pipeline —
      a rollback is still a deployment: same approvals, same records
- [ ] Reverse config/parameter changes made by the release
- [ ] If the release included scheduled-job changes, restore the old schedule

## 4. Verify (previous version behaving like itself)

- [ ] Smoke-test the critical journeys (login, core transaction, enquiry)
- [ ] Error signatures back to pre-release baseline (analyser, same window size)
- [ ] Invalid-objects check clean; batch schedule intact for tonight
- [ ] Business contact confirms the affected function
- [ ] Stakeholder update: service restored by rollback, release withdrawn

## 5. Aftermath — protect the next release

- [ ] Failed build is quarantined: clearly tagged "do not deploy", with the reason
- [ ] Root-cause the failure offline, on the failed version — was it code,
      config, data, or an environment difference the test cycle missed?
- [ ] The re-release plan must name: the fix, the extra test that would
      have caught this, and the rollback decision point agreed in advance
- [ ] Permanent-fix section of the incident ticket filled in (see the
      Sev-2 runbook) — a rollback without this section guarantees a sequel
