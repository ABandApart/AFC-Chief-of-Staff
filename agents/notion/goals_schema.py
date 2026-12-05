"""Notion Goals database and Today page: schema and row projection (N11). Pure.

One Goal row per plan line per day (`plan_items`). Its Tasks relation is two-way
with the To-Do database's **Goal** column, and Notion computes **Done** (a rollup
counting ticked tasks) and **Progress** (Done ÷ Target), so progress moves the
moment a unit is ticked, with no sync delay. The CoS writes the other columns once,
when it creates the row, and never rewrites them. A Goal row added by hand is
shown but not imported.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from agents._lib.notion_client import rich_text

DATABASE_TITLE = "Goals"
SCHEMA_KEY = "goals_database"  # notion_sync key (entity_table notion_schema)
TODAY_TITLE = "Today"
TODAY_ICON = "📋"
TODAY_KEY = "today_page"
GOALS_VIEW_KEY = "today:goals_view"
TASKS_VIEW_KEY = "today:tasks_view"
HISTORY_VIEW_KEY = "today:history_view"

DESCRIPTION = (
    "One row per plan line per day, written by the CoS each plan morning. Target is "
    "the line's Count; Done and Progress are computed from the linked To-Do rows. "
    "A goal you add here is shown but not imported."
)

TODAY_INTRO = (
    "Today's goals with their progress, then today's to-dos grouped by goal. Tick a "
    "to-do when it's done, tick Dropped to remove it, and change Due to postpone it. "
    "The CoS moves the views to the new day each plan morning (06:00, Mon–Fri)."
)


def properties(todo_data_source_id: str, initiatives_data_source_id: str) -> dict[str, Any]:
    """The Goals schema at creation. Done and Progress are added afterwards
    (`COMPUTED`), because the rollup needs the Tasks relation to exist first."""
    return {
        "Goal": {"title": {}},
        "Day": {"date": {}},
        "Target": {"number": {"format": "number"}},
        "Order": {"number": {"format": "number"}},
        "Minutes": {"number": {"format": "number"}},
        "Standing": {"checkbox": {}},
        "Initiative": {"relation": {"data_source_id": initiatives_data_source_id,
                                    "type": "single_property", "single_property": {}}},
        "Tasks": {"relation": {"data_source_id": todo_data_source_id,
                               "type": "dual_property",
                               "dual_property": {"synced_property_name": "Goal"}}},
    }


COMPUTED = {
    "Done": {"rollup": {"relation_property_name": "Tasks", "rollup_property_name": "Done",
                        "function": "checked"}},
    "Progress": {"formula": {"expression":
                             'if(prop("Target") > 0, prop("Done") / prop("Target"), 0)'},
                 },
}


def goal_props(item: dict[str, Any], day: date) -> dict[str, Any]:
    """A new Goal row from a plan item (`plan_daily.todays_items` row)."""
    props: dict[str, Any] = {
        "Goal": {"title": rich_text(item["title"])},
        "Day": {"date": {"start": day.isoformat()}},
        "Target": {"number": item.get("count") or 1},
        "Order": {"number": item.get("position")},
        "Minutes": {"number": item.get("minutes")},
        "Standing": {"checkbox": bool(item.get("standing"))},
    }
    if item.get("initiative_page_id"):
        props["Initiative"] = {"relation": [{"id": item["initiative_page_id"]}]}
    return props


def goals_filter(prop_ids: dict[str, str], day: date) -> dict[str, Any]:
    """The Today page's Goals view: the day's goals."""
    return {"property": prop_ids.get("Day", "Day"), "date": {"equals": day.isoformat()}}


def tasks_filter(prop_ids: dict[str, str], day: date) -> dict[str, Any]:
    """The Today page's To-dos view: tasks due that day, not dropped, not cards."""
    return {"and": [
        {"property": prop_ids.get("CoS id", "CoS id"), "number": {"is_not_empty": True}},
        {"property": prop_ids.get("Dropped", "Dropped"), "checkbox": {"equals": False}},
        {"property": prop_ids.get("Due", "Due"), "date": {"equals": day.isoformat()}},
    ]}
