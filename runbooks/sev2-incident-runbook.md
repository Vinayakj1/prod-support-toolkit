# Sev-2 Incident Runbook

*Template — copy it into your incident ticket / channel at declaration and
work down it. Adapt names and thresholds to your organisation.*

**Severity reminder:** Sev-2 = a critical business service is degraded or
down for many users, or a key function (e.g. payments) is failing at a
material rate, but the business is not fully stopped (that's Sev-1).

---

## Roles (name a person for each, in the ticket)

| Role | Person | Owns |
|---|---|---|
| Incident lead | | Decisions, timeline, escalation — *not* hands-on fixing |
| Technical lead (L3) | | Diagnosis, mitigation, evidence |
| Comms owner | | Stakeholder updates on the cadence below |
| DBA / infra on-call | | Database and platform actions |
| Business contact | | Impact confirmation, workaround acceptance |

## First 15 minutes

- [ ] Declare the incident: open the ticket, start the timeline, page the bridge
- [ ] State the impact in one sentence: *what* is failing, *for whom*, *since when*
- [ ] Comms owner sends the first stakeholder update (template below) — even if it only says "we're investigating"
- [ ] Technical lead: capture the failure shape — run the log analyser on the incident window; note top error signature, count, start time
- [ ] Check the obvious four, in order: **recent deployment? recent batch/config change? database health? downstream/interface down?**
- [ ] Freeze changes: no unrelated deployments until the incident closes

## Diagnosis loop (repeat until mitigated)

- [ ] One hypothesis at a time, written in the ticket before testing it
- [ ] Evidence before action: query/output/log excerpt pasted into the ticket *before* any fix is applied
- [ ] Mitigation first, root cause second — restore service with the safest reversible step (rollback, restart, failover, pause the offending job), then keep diagnosing
- [ ] Any production action (kill session, data fix, config change) is named in the ticket with who approved it

## Stakeholder update template

```
SEV-2 UPDATE — [service] — [HH:MM IST]
Impact    : [what users/business see, quantified if possible]
Since     : [start time]
Status    : Investigating / Mitigating / Monitoring
What we know : [top error, suspected area — facts only]
What we're doing : [current action]
Next update    : [time, max 30 min for Sev-2]
Workaround     : [if any, or "none yet"]
```

## Evidence to capture before closing

- [ ] Log excerpt / analyser summary for the incident window
- [ ] Relevant diagnostic output (blocking session, top SQL, tablespace — whichever applied)
- [ ] Timeline: detection → declaration → mitigation → recovery, with times
- [ ] What changed to fix it, and who approved it
- [ ] Monitoring proof: error rate / success rate back to normal for an agreed soak period (e.g. 30–60 min)

## Closure and the permanent fix (the part that matters)

An incident is **mitigated** when service recovers. It is **closed** when
the permanent fix is agreed and tracked. Fill this in before the ticket
leaves the queue:

- **Root cause:** [the actual mechanism, not "database was slow"]
- **Why wasn't it caught earlier?** [monitoring gap / test gap / change gap]
- **Permanent fix:** [code fix / index / pool config / job schedule / alert] — owner + target date, raised as its own ticket
- **Detection improvement:** [new alert or dashboard that would page us sooner next time]
- **Runbook update needed?** [yes → update the specific runbook, link it]

## Common Sev-2 traps

- Fixing in the chat instead of the ticket — six hours later nobody can reconstruct what happened
- Three people restarting three different things at once
- Declaring recovery on the first green minute — wait for the soak period
- Closing the ticket at mitigation, so the same incident returns next month-end
