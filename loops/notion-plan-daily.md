---
name: notion-plan-daily
schedule: "0 6 * * 1-5"
trigger_kind: scheduled
enabled: true
command: uv run python -m agents.notion.plan_daily
description: Carry forward unfinished plan tasks, create today's goals and unit tasks, set the dashboard's Daily plan view and the Today page, and post the #tasks summary (PRD-notion-integration.md N7, N11).
---

# Notion daily plan (N7, N11)

Runs `agents/notion/plan_daily.py` at 06:00 Monday to Friday. On a day of the
active plan (imported with `cli.notion_plan_import`), each run:

1. closes unfinished standing tasks from earlier days as `skipped` and moves every
   other unfinished plan task's due date to today, unit by unit (dropped tasks
   stay where they are);
2. creates a Goal row in Notion for each of today's plan lines (N11);
3. creates today's plan tasks, one per unit of each line's Count, which the
   `notion-todo-sync` loop pushes to the To-Do database, linked to their Goal,
   within 5 minutes;
4. posts a 3-line summary to #tasks and the Briefing page on the run that created
   today's tasks;
5. adds the "📋 Daily plan" view to the quarter's dashboard if it's missing and
   sets its Due window to the last five plan days, and points the 📋 Today page's
   Goals and To-dos views at today.

On any other day it does nothing. A re-run the same day creates nothing, carries
nothing, and doesn't post again.

**What activation starts:** nothing billable. A few SQL queries, about 5 Notion
requests a day, one Discord post, and one `agent_runs` row
(`agent_name='notion-sync'`, `function_label='plan_daily'`, `usd_cost=0`). It
shipped `enabled: false` per `loops/README.md` and was enabled 2026-11-11 after
barry-agent's live setup and import (N7 E2) and the operator's go-ahead.

Health check any time:

```
uv run python -m agents.notion.plan_daily --dry-run
psql -U barry_agent aiadaptive_cos -c "SELECT pi.day, count(DISTINCT pi.id) AS goals, sum(pi.count) AS units, count(pu.id) AS made, count(pi.goal_notion_page_id) FILTER (WHERE pu.unit IS NOT DISTINCT FROM 1 OR pu.id IS NULL) AS goal_rows FROM plan_items pi LEFT JOIN plan_units pu ON pu.plan_item_id = pi.id GROUP BY 1 ORDER BY 1"
```

On a plan day after 06:00, today's row should show `made` equal to `units`, and a
Goal row for every goal once the Goals database exists.
