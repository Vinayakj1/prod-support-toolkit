-- ============================================================================
-- 01-long-running-sessions.sql
-- ----------------------------------------------------------------------------
-- WHAT IT ANSWERS : Which sessions are currently ACTIVE, what SQL are they
--                   running, and how long have they been running it?
-- WHEN TO RUN IT  : First check when users report "the application is slow"
--                   or a batch overruns — is something actually running long,
--                   or is everything waiting?
-- HOW TO READ IT  : Sorted by elapsed time, worst first. Look for:
--                     * one session running far longer than the rest
--                       (candidate blocker / runaway job),
--                     * many sessions on the SAME sql_id (the application
--                       is hammering one statement),
--                     * EVENT column showing waits (db file sequential read,
--                       direct path read, etc.) vs ON CPU.
-- CAUTION         : Needs SELECT on V$SESSION and V$SQL (usually via
--                   SELECT_CATALOG_ROLE or DBA grant). Read-only, but don't
--                   run it in a tight loop — it queries dynamic perf views.
-- ============================================================================

SELECT s.sid,
       s.serial#,
       s.username,
       s.program,
       s.machine,
       s.status,
       s.event,
       s.seconds_in_wait,
       ROUND(s.last_call_et / 60, 1)        AS minutes_running,
       s.sql_id,
       SUBSTR(q.sql_text, 1, 120)           AS sql_snippet
FROM   v$session s
LEFT   JOIN v$sql q
       ON q.sql_id = s.sql_id
      AND q.child_number = s.sql_child_number
WHERE  s.status = 'ACTIVE'
  AND  s.type   = 'USER'
  AND  s.username IS NOT NULL
ORDER  BY s.last_call_et DESC
FETCH  FIRST 30 ROWS ONLY;
