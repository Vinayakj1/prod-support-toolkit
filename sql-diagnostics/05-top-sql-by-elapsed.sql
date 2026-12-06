-- ============================================================================
-- 05-top-sql-by-elapsed.sql
-- ----------------------------------------------------------------------------
-- WHAT IT ANSWERS : Which SQL statements have consumed the most database
--                   time since they entered the cursor cache, and what does
--                   each execution cost on average?
-- WHEN TO RUN IT  : "The database is slow" with no single obvious culprit;
--                   after an incident, to prove (or rule out) a suspect
--                   statement; before/after a tuning change, to compare.
-- HOW TO READ IT  : Total elapsed time finds the statements that hurt the
--                   SYSTEM; avg elapsed per execution finds the statements
--                   that hurt individual USERS. A statement with huge
--                   executions and small avg time is a chatty-application
--                   problem (see the row-by-row pattern); a statement with
--                   few executions and huge avg time is a tuning problem
--                   (plan, indexes, statistics). Take the SQL_ID into
--                   DBMS_XPLAN.DISPLAY_CURSOR for the actual plan.
-- CAUTION         : V$SQL holds statements still in the shared pool — it is
--                   a window, not history (use AWR / DBA_HIST_SQLSTAT for
--                   history, which needs the Diagnostics Pack licence).
--                   Read-only; needs SELECT_CATALOG_ROLE or DBA.
-- ============================================================================

SELECT sql_id,
       executions,
       ROUND(elapsed_time / 1000000, 1)              AS total_elapsed_sec,
       ROUND(elapsed_time / NULLIF(executions, 0) / 1000, 1)
                                                     AS avg_elapsed_ms,
       ROUND(cpu_time / 1000000, 1)                  AS total_cpu_sec,
       buffer_gets,
       ROUND(buffer_gets / NULLIF(executions, 0))    AS gets_per_exec,
       disk_reads,
       rows_processed,
       parsing_schema_name,
       SUBSTR(sql_text, 1, 140)                      AS sql_snippet
FROM   v$sql
WHERE  executions > 0
ORDER  BY elapsed_time DESC
FETCH  FIRST 20 ROWS ONLY;
