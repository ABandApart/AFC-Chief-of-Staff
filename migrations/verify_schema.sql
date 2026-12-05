-- =============================================================================
-- verify_schema.sql — confirms migration 0001 applied cleanly
-- =============================================================================
-- Run via:  psql "$DB_URL" -f migrations/verify_schema.sql
-- Or paste into Supabase SQL Editor.
-- Expects 43 tables and 2 extensions. Reports FAIL lines if anything missing.
-- (Baseline 0001 was 18 with `facts`; 0006 dropped `facts`, and 0003/0005/0007
-- added `capture_messages` + `playbook_publications` + `channel_state`
-- → 18 - 1 + 3 = 20; 0009 added `tool_invocations` → 21; 0013 added the six
-- `outreach_*` tables → 27; 0018/0019/0022/0025 added `outreach_discoveries`,
-- `outreach_segment_scores`, `outreach_icp_models`, `gmail_channel_state` → 31;
-- 0029 added `outreach_hypotheses`, `outreach_segments`, `outreach_sourcing_runs`
-- → 34; 0030 added `clients` → 35; 0032 added `notion_sync` → 36; 0033 added
-- `okr_objectives`, `okr_key_results`, `okr_initiatives` → 39; 0035 added
-- `okr_snapshots` → 40; 0037 added `plans`, `plan_items` → 42; 0041 added `plan_units` → 43. 0017 was never used; 0028 belongs to the
-- unmerged Phase 10 branch.)
-- =============================================================================

\echo
\echo '=== Extensions ==='
SELECT
    CASE WHEN COUNT(*) FILTER (WHERE extname = 'vector')  = 1 THEN 'OK   vector'    ELSE 'FAIL vector NOT installed'  END AS check_vector,
    CASE WHEN COUNT(*) FILTER (WHERE extname = 'pg_trgm') = 1 THEN 'OK   pg_trgm'   ELSE 'FAIL pg_trgm NOT installed' END AS check_trgm
FROM pg_extension;

\echo
\echo '=== Expected tables (43) ==='
WITH expected(name) AS (VALUES
    ('agent_runs'),
    ('approval_queue'),
    ('buffer_posts'),
    ('capture_messages'),
    ('channel_state'),
    ('clients'),
    ('content_items'),
    ('content_pipeline'),
    ('dashboard'),
    ('decisions'),
    ('follow_ups'),
    ('gmail_channel_state'),
    ('icp_signals'),
    ('interest_signals'),
    ('meeting_transcripts'),
    ('notion_sync'),
    ('okr_initiatives'),
    ('okr_key_results'),
    ('okr_objectives'),
    ('okr_snapshots'),
    ('outcomes'),
    ('outreach_discoveries'),
    ('outreach_events'),
    ('outreach_evidence'),
    ('outreach_hypotheses'),
    ('outreach_icp_models'),
    ('outreach_packets'),
    ('outreach_segment_scores'),
    ('outreach_segments'),
    ('outreach_sourcing_runs'),
    ('outreach_targets'),
    ('outreach_touches'),
    ('outreach_watch_signals'),
    ('people'),
    ('plan_items'),
    ('plan_units'),
    ('plans'),
    ('playbook_publications'),
    ('prospects'),
    ('sources'),
    ('task_candidates'),
    ('tasks'),
    ('tool_invocations')
)
SELECT
    e.name,
    CASE WHEN t.table_name IS NULL THEN 'FAIL missing' ELSE 'OK' END AS status
FROM expected e
LEFT JOIN information_schema.tables t
       ON t.table_schema = 'public' AND t.table_name = e.name
ORDER BY e.name;

\echo
\echo '=== Index spot-check (should show pgvector HNSW indexes) ==='
SELECT
    schemaname,
    tablename,
    indexname
FROM pg_indexes
WHERE schemaname = 'public'
  AND indexname LIKE '%_embedding_idx'
ORDER BY tablename;

\echo
\echo '=== Dashboard singleton row ==='
SELECT
    CASE WHEN COUNT(*) = 1 THEN 'OK   dashboard singleton seeded'
         WHEN COUNT(*) = 0 THEN 'FAIL dashboard row missing — re-run migration'
         ELSE                   'FAIL multiple dashboard rows — schema corrupted'
    END AS status
FROM dashboard;

\echo
\echo '=== Track I read layer (migration 0008): brain_reader role + v_* views ==='
SELECT
    CASE WHEN EXISTS (SELECT FROM pg_roles WHERE rolname = 'brain_reader')
         THEN 'OK   brain_reader role present'
         ELSE 'FAIL brain_reader role missing — apply migration 0008'
    END AS role_status;

WITH expected(name) AS (
    VALUES ('v_open_followups'), ('v_pending_task_candidates'),
           ('v_prospect'), ('v_new_prospects'), ('v_spend_summary')
)
SELECT
    e.name AS view_name,
    CASE WHEN v.table_name IS NOT NULL THEN 'OK' ELSE 'MISSING' END AS status
FROM expected e
LEFT JOIN information_schema.views v
       ON v.table_schema = 'public' AND v.table_name = e.name
ORDER BY e.name;

\echo
\echo '=== Track O outreach layer (migration 0013): views, S1, audit triggers ==='
WITH expected(name) AS (
    VALUES ('v_outreach_scored'), ('v_outreach_evidence_display'), ('v_outreach_capacity'),
           ('v_outreach_hypothesis_results')  -- 0029
)
SELECT
    e.name AS view_name,
    CASE WHEN v.table_name IS NOT NULL THEN 'OK' ELSE 'MISSING' END AS status
FROM expected e
LEFT JOIN information_schema.views v
       ON v.table_schema = 'public' AND v.table_name = e.name
ORDER BY e.name;

-- The S1 bands are AUTHORITATIVE here, not in playbook prose (R6). Non-monotonic
-- by design: 5 inside day 14, 3 through the middle, 5 again across the day-60
-- hinge, 1 past day 90. A naive "older is worse" ladder deletes the
-- highest-converting moment in the method, so assert the shape, not just presence.
SELECT
    CASE WHEN outreach_s1(CURRENT_DATE - 14) = 5
          AND outreach_s1(CURRENT_DATE - 30) = 3
          AND outreach_s1(CURRENT_DATE - 60) = 5
          AND outreach_s1(CURRENT_DATE - 91) = 1
         THEN 'OK   outreach_s1 bands 5/3/5/1 (day-60 hinge intact)'
         ELSE 'FAIL outreach_s1 bands wrong — check migration 0013 against 35- §4'
    END AS s1_status;

WITH expected(tbl) AS (
    VALUES ('outreach_targets'), ('outreach_touches'), ('outreach_evidence'),
           ('outreach_hypotheses'), ('outreach_segments')  -- 0029
)
SELECT
    e.tbl AS audited_table,
    CASE WHEN EXISTS (
        SELECT FROM pg_trigger g
        JOIN pg_class c ON c.oid = g.tgrelid
        WHERE c.relname = e.tbl AND g.tgname = e.tbl || '_audit' AND NOT g.tgisinternal
    ) THEN 'OK' ELSE 'FAIL audit trigger missing' END AS status
FROM expected e
ORDER BY e.tbl;

-- Vocabulary constraints (migration 0014). `stage` must be NULLABLE — a target
-- whose stage is genuinely unknown has to be able to say so, because 0013's
-- not-null rule is what forced six fabricated stages into the first real import.
SELECT
    CASE WHEN NOT EXISTS (
             SELECT FROM pg_constraint WHERE conname = 'outreach_targets_stage_ck')
          AND EXISTS (
             SELECT FROM pg_constraint WHERE conname = 'outreach_targets_stage_values_ck')
          AND EXISTS (
             SELECT FROM pg_constraint WHERE conname = 'outreach_targets_trigger_kind_ck')
          AND (SELECT is_nullable FROM information_schema.columns
                WHERE table_name = 'outreach_targets' AND column_name = 'stage') = 'YES'
         THEN 'OK   0014 vocabulary: stage nullable + value-checked, trigger_kind pinned'
         ELSE 'FAIL 0014 not applied cleanly — check stage nullability and the two CHECKs'
    END AS vocabulary_status;

-- View-column drift. `v_outreach_scored` is `SELECT t.*, <computed>`, and a
-- view's column list is FROZEN at creation — so any migration adding a column to
-- outreach_targets must drop and recreate it (0016 had to). Without this check
-- the drift shows up as "column X does not exist" from a query against the view
-- while the column plainly exists on the table.
SELECT
    CASE WHEN NOT EXISTS (
        SELECT c.column_name
        FROM information_schema.columns c
        WHERE c.table_schema = 'public' AND c.table_name = 'outreach_targets'
        EXCEPT
        SELECT v.column_name
        FROM information_schema.columns v
        WHERE v.table_schema = 'public' AND v.table_name = 'v_outreach_scored'
    ) THEN 'OK   v_outreach_scored exposes every outreach_targets column'
      ELSE 'FAIL v_outreach_scored is stale — recreate it (see migration 0016)'
    END AS view_drift_status;

-- The runtime app connects as barry_agent; objects it must write have to be
-- owned by it (the bug 0011 fixed for tool_invocations — silent write failures).
SELECT
    c.relname AS outreach_table,
    CASE WHEN pg_get_userbyid(c.relowner) = 'barry_agent'
         THEN 'OK' ELSE 'FAIL owner is ' || pg_get_userbyid(c.relowner) END AS owner_status
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind = 'r'
  AND (c.relname LIKE 'outreach%' OR c.relname LIKE 'gmail%')
ORDER BY c.relname;

\echo
\echo '=== Autonomous sourcing (migration 0029) ==='
SELECT
    CASE WHEN (SELECT cold_ceiling FROM v_outreach_capacity) = 150
         THEN 'OK   live-sequence cap is 150 (D1)'
         ELSE 'FAIL live-sequence cap is not 150 — check migration 0029' END AS capacity_status,
    CASE WHEN (SELECT count(*) FROM outreach_segments WHERE in_list) >= 6
         THEN 'OK   in-list segments seeded'
         ELSE 'FAIL outreach_segments missing the six workbook segments' END AS segments_status,
    CASE WHEN to_regclass('outreach_sourcing_runs') IS NOT NULL
         THEN 'OK   outreach_sourcing_runs present'
         ELSE 'MISSING outreach_sourcing_runs' END AS runs_status;

\echo
\echo '=== Outcome attribution (migration 0030) ==='
SELECT
    CASE WHEN EXISTS (SELECT FROM information_schema.columns
                      WHERE table_name = 'outcomes' AND column_name = 'client_id')
         THEN 'OK   outcomes.client_id present'
         ELSE 'FAIL outcomes.client_id missing — check migration 0030' END AS client_id_status,
    CASE WHEN EXISTS (SELECT FROM information_schema.columns
                      WHERE table_name = 'outcomes' AND column_name = 'attributed_target_id')
         THEN 'OK   outcomes.attributed_target_id present'
         ELSE 'FAIL outcomes.attributed_target_id missing — check migration 0030' END AS target_link_status,
    CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = 'clients') = 'barry_agent'
         THEN 'OK   clients owned by barry_agent'
         ELSE 'FAIL clients not owned by barry_agent — runtime writes will fail' END AS clients_owner_status;

\echo
\echo '=== Contract outcomes need a client (migration 0031) ==='
SELECT
    CASE WHEN EXISTS (SELECT FROM pg_constraint
                      WHERE conname = 'outcomes_engagement_has_client_ck')
         THEN 'OK   outcomes_engagement_has_client_ck present'
         ELSE 'MISSING outcomes_engagement_has_client_ck — apply 0031 with the /outcome cog deploy' END AS contract_client_status;

\echo
\echo '=== Notion sync map (migration 0032) ==='
SELECT
    CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = 'notion_sync') = 'barry_agent'
         THEN 'OK   notion_sync owned by barry_agent'
         ELSE 'FAIL notion_sync missing or not owned by barry_agent — check migration 0032' END AS notion_sync_status;

\echo
\echo '=== OKR cache (migration 0033) ==='
SELECT t AS okr_table,
    CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = t) = 'barry_agent'
         THEN 'OK   ' || t || ' owned by barry_agent'
         ELSE 'FAIL ' || t || ' missing or not owned by barry_agent — check migration 0033' END AS okr_status
FROM (VALUES ('okr_objectives'), ('okr_key_results'), ('okr_initiatives')) AS v(t);

\echo
\echo '=== Task initiatives and To-Do sync (migration 0034) ==='
SELECT tbl || '.' || col AS n3_column,
    CASE WHEN EXISTS (SELECT 1 FROM information_schema.columns
                      WHERE table_schema = 'public' AND table_name = tbl AND column_name = col)
         THEN 'OK' ELSE 'FAIL missing — apply migration 0034' END AS n3_status
FROM (VALUES ('task_candidates', 'okr_initiative_id'), ('task_candidates', 'due_date'),
             ('tasks', 'okr_initiative_id'), ('notion_sync', 'synced_done')) AS v(tbl, col);

\echo
\echo '=== To-Do per-field sync state (migration 0036) ==='
SELECT CASE WHEN EXISTS (SELECT 1 FROM information_schema.columns
                         WHERE table_schema = 'public' AND table_name = 'notion_sync'
                           AND column_name = 'synced_fields')
            THEN 'OK   notion_sync.synced_fields' ELSE 'FAIL notion_sync.synced_fields missing — apply migration 0036' END AS synced_fields_status;

\echo
\echo '=== OKR snapshots (migration 0035) ==='
SELECT
    CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = 'okr_snapshots') = 'barry_agent'
         THEN 'OK   okr_snapshots owned by barry_agent'
         ELSE 'FAIL okr_snapshots missing or not owned by barry_agent — check migration 0035' END AS okr_snapshots_status;

\echo
\echo '=== Daily plan (migration 0037) ==='
SELECT t AS table_name,
       CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = t AND relkind = 'r') = 'barry_agent'
            THEN 'OK' ELSE 'FAIL missing or not owned by barry_agent — apply migration 0037' END AS status
FROM (VALUES ('plans'), ('plan_items'), ('plan_units')) AS v(t);

\echo
\echo '=== Outreach leads (migration 0038) ==='
SELECT CASE WHEN EXISTS (SELECT 1 FROM information_schema.columns
                         WHERE table_schema = 'public' AND table_name = 'outreach_targets'
                           AND column_name = 'start_on')
             AND (SELECT pg_get_constraintdef(oid) FROM pg_constraint
                  WHERE conname = 'outreach_targets_seq_ck') NOT LIKE '%stage%'
            THEN 'OK   outreach_targets.start_on; seq_ck without stage'
            ELSE 'FAIL apply migration 0038' END AS outreach_leads_status;

\echo
\echo '=== Ted findings (migration 0040) ==='
SELECT
    CASE WHEN (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE relname = 'ted_findings' AND relkind = 'r') = 'barry_agent'
         THEN 'OK   ted_findings owned by barry_agent'
         ELSE 'FAIL ted_findings missing or not owned by barry_agent — apply migration 0040' END AS ted_findings_status;

\echo
\echo '=== Summary ==='
SELECT
    (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public') AS total_tables,
    (SELECT COUNT(*) FROM pg_extension WHERE extname IN ('vector', 'pg_trgm')) AS expected_extensions;
