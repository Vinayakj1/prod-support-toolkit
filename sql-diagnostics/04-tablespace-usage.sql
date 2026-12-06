-- ============================================================================
-- 04-tablespace-usage.sql
-- ----------------------------------------------------------------------------
-- WHAT IT ANSWERS : How full is each tablespace, in GB and percent, and how
--                   much can it still grow (autoextend taken into account)?
-- WHEN TO RUN IT  : On ORA-01653 / ORA-01654 ("unable to extend table"),
--                   as a weekly health check, and before month-end / bulk
--                   batch runs that load large volumes (statement files,
--                   audit history, interface staging tables).
-- HOW TO READ IT  : Watch PCT_USED_OF_MAX, not just current size: a small
--                   tablespace at 98% with no autoextend is an incident
--                   waiting for tonight's batch; a large one at 85% with
--                   200 GB of autoextend headroom is fine. UNDO and TEMP
--                   spikes usually point back to a long-running transaction
--                   (see 01-long-running-sessions.sql).
-- CAUTION         : Needs SELECT on DBA_DATA_FILES / DBA_FREE_SPACE /
--                   DBA_TEMP_FILES (DBA or SELECT_CATALOG_ROLE). Read-only.
--                   Adding datafiles / resizing is a DBA change action.
-- ============================================================================

SELECT df.tablespace_name,
       ROUND(SUM(df.bytes) / 1024 / 1024 / 1024, 2)            AS size_gb,
       ROUND(NVL(fs.free_bytes, 0) / 1024 / 1024 / 1024, 2)    AS free_gb,
       ROUND(SUM(df.maxbytes) / 1024 / 1024 / 1024, 2)         AS max_gb,
       ROUND(
         100 * (SUM(df.bytes) - NVL(fs.free_bytes, 0))
             / NULLIF(SUM(CASE WHEN df.maxbytes = 0
                               THEN df.bytes ELSE df.maxbytes END), 0),
         1)                                                    AS pct_used_of_max
FROM   dba_data_files df
LEFT   JOIN (SELECT tablespace_name, SUM(bytes) AS free_bytes
             FROM   dba_free_space
             GROUP  BY tablespace_name) fs
       ON fs.tablespace_name = df.tablespace_name
GROUP  BY df.tablespace_name, fs.free_bytes
ORDER  BY pct_used_of_max DESC;
