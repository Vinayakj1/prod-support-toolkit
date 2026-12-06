-- ============================================================================
-- 02-blocking-locks.sql
-- ----------------------------------------------------------------------------
-- WHAT IT ANSWERS : Who is blocking whom? Returns the lock tree: the root
--                   blocker session at the top, and every waiter under it.
-- WHEN TO RUN IT  : Transactions timing out, sessions piling up in
--                   "enq: TX - row lock contention", application threads
--                   stuck while the database looks idle. Classic cause in
--                   banking apps: an uncommitted update from a batch job or
--                   a forgotten session in a SQL tool.
-- HOW TO READ IT  : Start from the row(s) with level 0 / "ROOT BLOCKER" —
--                   that session is the one to investigate (what is it, who
--                   owns it, can it commit/rollback/be killed per process?).
--                   Waiters below it are victims, not causes. Note the
--                   object and row the root is holding.
-- CAUTION         : Needs SELECT on V$SESSION / V$LOCK (SELECT_CATALOG_ROLE
--                   or DBA). This script only REPORTS. Killing a session
--                   (ALTER SYSTEM KILL SESSION) is a DBA action with your
--                   incident process's approval — never improvise it.
-- ============================================================================

SELECT LEVEL,
       CASE WHEN LEVEL = 1 THEN 'ROOT BLOCKER' ELSE 'waiting' END AS role,
       s.sid,
       s.serial#,
       s.username,
       s.program,
       s.machine,
       s.event,
       s.seconds_in_wait,
       s.blocking_session,
       o.object_name,
       q.sql_id,
       SUBSTR(q.sql_text, 1, 100) AS sql_snippet
FROM   v$session s
LEFT   JOIN v$locked_object lo
       ON lo.session_id = s.sid
LEFT   JOIN dba_objects o
       ON o.object_id = lo.object_id
LEFT   JOIN v$sql q
       ON q.sql_id = s.sql_id
      AND q.child_number = s.sql_child_number
WHERE  s.blocking_session IS NOT NULL
   OR  s.sid IN (SELECT blocking_session
                 FROM   v$session
                 WHERE  blocking_session IS NOT NULL)
CONNECT BY PRIOR s.sid = s.blocking_session
START  WITH s.blocking_session IS NULL
        AND s.sid IN (SELECT blocking_session
                      FROM   v$session
                      WHERE  blocking_session IS NOT NULL)
ORDER  SIBLINGS BY s.seconds_in_wait DESC;
