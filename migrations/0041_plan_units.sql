-- =============================================================================
-- Migration 0041: plan_units (discrete daily to-dos)
-- =============================================================================
-- Spec: architecture/PRD-notion-integration.md N11 (N-S22).
-- A plan line can carry a Count. Each unit is its own task, linked through
-- `plan_units`, under a Goal row in Notion (`plan_items.goal_notion_page_id`).
-- Every plan item that already has a task becomes unit 1 of that item.
-- `plan_items.task_id` is kept for history and is no longer written.
-- `tasks.status` gains 'dropped' (N11), which needs no DDL (no CHECK).
--
-- Apply: psql aiadaptive_cos -f migrations/0041_plan_units.sql
-- Idempotent.
-- =============================================================================

BEGIN;

ALTER TABLE plan_items ADD COLUMN IF NOT EXISTS count SMALLINT NOT NULL DEFAULT 1;
ALTER TABLE plan_items ADD COLUMN IF NOT EXISTS goal_notion_page_id TEXT;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'plan_items_count_ck') THEN
        ALTER TABLE plan_items ADD CONSTRAINT plan_items_count_ck CHECK (count BETWEEN 1 AND 50);
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS plan_units (
    id            BIGSERIAL PRIMARY KEY,
    plan_item_id  BIGINT NOT NULL REFERENCES plan_items(id) ON DELETE CASCADE,
    unit          SMALLINT NOT NULL CHECK (unit >= 1),
    task_id       BIGINT NOT NULL UNIQUE REFERENCES tasks(id),
    UNIQUE (plan_item_id, unit)
);

INSERT INTO plan_units (plan_item_id, unit, task_id)
SELECT id, 1, task_id FROM plan_items WHERE task_id IS NOT NULL
ON CONFLICT DO NOTHING;

ALTER TABLE plan_units OWNER TO barry_agent;
ALTER SEQUENCE plan_units_id_seq OWNER TO barry_agent;

COMMIT;
