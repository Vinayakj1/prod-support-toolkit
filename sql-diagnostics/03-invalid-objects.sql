-- ============================================================================
-- 03-invalid-objects.sql
-- ----------------------------------------------------------------------------
-- WHAT IT ANSWERS : Which PL/SQL packages, procedures, functions, views or
--                   triggers are INVALID right now, and (where recorded)
--                   why did they fail to compile?
-- WHEN TO RUN IT  : Immediately after a deployment or patch, and whenever
--                   users hit ORA-04063 / ORA-04068 / "package body is not
--                   valid" style errors. Invalid objects after a release
--                   usually mean a dependency was changed or dropped.
-- HOW TO READ IT  : Group by owner first (application schema vs others).
--                   A single invalid view often means its base table changed;
--                   a cluster of invalid packages after a deployment usually
--                   means compile ORDER or a missing grant. Use the errors
--                   section to get the first real compile error per object —
--                   fix causes top-down: the object others depend on first.
-- CAUTION         : Read-only (DBA_OBJECTS / DBA_ERRORS need DBA or
--                   SELECT_CATALOG_ROLE; use ALL_OBJECTS / ALL_ERRORS for
--                   your own schema). Recompiling (ALTER ... COMPILE or
--                   DBMS_UTILITY.COMPILE_SCHEMA) is a change — do it under
--                   your release/incident process, not from this script.
-- ============================================================================

-- Part 1: the invalid objects
SELECT owner,
       object_type,
       object_name,
       status,
       last_ddl_time
FROM   dba_objects
WHERE  status = 'INVALID'
  AND  object_type IN ('PACKAGE', 'PACKAGE BODY', 'PROCEDURE', 'FUNCTION',
                       'VIEW', 'TRIGGER', 'TYPE', 'TYPE BODY')
ORDER  BY owner, object_type, object_name;

-- Part 2: the first compile error per invalid object (why it failed)
SELECT e.owner,
       e.type,
       e.name,
       e.sequence,
       e.line,
       e.text AS error_text
FROM   dba_errors e
WHERE  (e.owner, e.type, e.name) IN
       (SELECT owner, object_type, object_name
        FROM   dba_objects
        WHERE  status = 'INVALID')
  AND  e.sequence <= 3
ORDER  BY e.owner, e.type, e.name, e.sequence;
