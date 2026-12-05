"""Notion To-Do database: schema, row projection, and the Done merge (N3). Pure.

One row per task. **Notion is the source of truth for the row's content**
(N-S17, operator 2026-11-10): Task, Due, Initiative, and Done. The CoS writes a
new row in full, then merges each of those fields on its own: an edit in Notion
always wins, and a change made in Discord (`/initiative`, the #tasks Done button)
reaches Notion only if that field wasn't edited in Notion since the last sync.
The CoS still writes Source, Created, and CoS id. A row added by hand becomes a
task. The Initiative relation is one-way (`single_property`), so the master
Initiatives database gains no column.

**Neutral titles (N-D9).** A task from an outreach or inbound source names a
prospect, so its real title never reaches Notion: it pushes as a fixed phrase plus
the CoS id. The real text stays in Postgres and Discord.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from agents._lib.notion_client import rich_text

DATABASE_TITLE = "To-Do"
SCHEMA_KEY = "todo_database"  # notion_sync key (entity_table notion_schema)
SYNC_TABLE = "tasks"  # notion_sync.entity_table for To-Do rows

# task_candidates.source_type → the To-Do Source option.
SOURCES = {"discovery": "discovery", "outreach_stale_signal": "outreach",
           "inbound_lead": "inbound", "operator": "operator",
           "outreach_touch": "outreach"}  # an outreach touch's task (N8)
# A task imported from a row added by hand in Notion has no Task Tinder candidate.
IMPORTED_SOURCE = "notion"
# A task the daily plan created (N7).
PLAN_SOURCE = "plan"
# Sources whose rows had neutral titles until N8 reversed N-D9 (operator,
# 2026-11-12). Their titles were never merged, so the first sync after N8 pushes
# the real title instead of pulling the neutral phrase into Postgres.
FORMERLY_NEUTRAL = frozenset({"outreach_stale_signal", "inbound_lead"})

DESCRIPTION = (
    "Your to-do list. Edit Task, Due, Initiative, Done, and Dropped here: your edits win. "
    "To remove a to-do, tick Dropped (trashing the row does the same). "
    "Discord's /initiative and the #tasks Done button change a row only where you "
    "haven't edited it since the last sync. A row you add here becomes a task within "
    "5 minutes. Source, Created, CoS id, Minutes, Planned for, and Context are written "
    "by the CoS."
)


def properties(initiatives_data_source_id: str) -> dict[str, Any]:
    """The To-Do schema at creation. The Key Result rollup is added afterwards
    (`ROLLUP`), because it needs the Initiative relation to exist first."""
    return {
        "Task": {"title": {}},
        "Initiative": {"relation": {"data_source_id": initiatives_data_source_id,
                                    "type": "single_property", "single_property": {}}},
        "Done": {"checkbox": {}},
        "Due": {"date": {}},
        "Source": {"select": {"options": [{"name": n, "color": "default"} for n in
                                          dict.fromkeys((*SOURCES.values(), IMPORTED_SOURCE,
                                                         PLAN_SOURCE))]}},
        "Created": {"date": {}},
        "CoS id": {"number": {"format": "number"}},
        **PLAN_PROPERTIES,
        **N11_PROPERTIES,
        **CARD_PROPERTIES,
    }


# Added for the daily plan (N7). CoS-written, like Source. `cli.notion_plan_setup`
# adds them, and the `plan` Source option, to a To-Do database made before N7.
PLAN_PROPERTIES = {
    "Minutes": {"number": {"format": "number"}},
    "Planned for": {"date": {}},
    "Context": {"rich_text": {}},
}


# Added for discrete to-dos (N11). Dropped is Notion-owned, like Done: ticked, the
# task is dropped. The Goal relation is the other side of Goals → Tasks, so the
# Goals database creates it; `cli.notion_plan_setup` adds both.
N11_PROPERTIES = {
    "Dropped": {"checkbox": {}},
}


# Task Tinder cards as To-Do rows (N9 I1, operator 2026-11-12). A row with a Card id
# and no CoS id is an undecided card, not a task. barry-admin adds these columns.
CARD_DECISIONS = ("Accept", "Decline", "Defer")
CARD_PROPERTIES = {
    "Decision": {"select": {"options": [{"name": d, "color": "default"}
                                        for d in CARD_DECISIONS]}},
    "Defer until": {"date": {}},
    "Evidence": {"rich_text": {}},
    "Confidence": {"number": {"format": "number"}},
    "Card id": {"number": {"format": "number"}},
}


def is_card(page: dict[str, Any]) -> bool:
    """A Task Tinder card row: a Card id and no CoS id (pure)."""
    props = page.get("properties") or {}
    return ((props.get("Card id") or {}).get("number") is not None
            and (props.get("CoS id") or {}).get("number") is None)


ROLLUP = {"Key Result": {"rollup": {"relation_property_name": "Initiative",
                                    "rollup_property_name": "Key Result",
                                    "function": "show_original"}}}
REQUIRED = (*properties("x"), *ROLLUP)


def title_for(task: dict[str, Any]) -> str:
    """The row title: the task's own title, for every source (N8 reversed N-D9)."""
    return str(task.get("title") or f"Task #{task['id']}")


def _date(value: date | datetime | None) -> dict[str, Any] | None:
    if value is None:
        return None
    day = value.date() if isinstance(value, datetime) else value
    return {"start": day.isoformat()}


def projection(task: dict[str, Any], *, done: bool) -> dict[str, Any]:
    """Every To-Do property, for a new row. After that, only the merge decides
    what is written (`merge_field`).

    `task` carries `id`, `title`, `source_type`, `due_date`, `created_at`, and
    `initiative_page_id` (None when unassigned or the initiative left Notion).
    """
    props = {**field_props(pg_values(task, done=done), ROW_FIELDS), **fact_props(task)}
    if task.get("goal_page_id"):
        # Set once, on the new row; never rewritten, so the operator can relink (N11).
        props["Goal"] = {"relation": [{"id": task["goal_page_id"]}]}
    return props


# --- the per-field merge (N-S17) -------------------------------------------------------

# Fields Notion owns. Each is merged on its own against the value both sides last
# agreed on (`notion_sync.synced_fields`). Source, Created, and CoS id stay
# CoS-written facts.
OWNED = ("title", "due", "initiative", "done", "dropped")
# The owned fields a new row is written with. Dropped is left out: a new row is
# never dropped, and the column may not exist before `cli.notion_plan_setup` runs.
ROW_FIELDS = ("title", "due", "initiative", "done")
PROPERTY = {"title": "Task", "due": "Due", "initiative": "Initiative", "done": "Done",
            "dropped": "Dropped"}


def owned_fields(task: dict[str, Any]) -> tuple[str, ...]:
    """The fields merged for this task: all of them, for every source (N8)."""
    return OWNED


def replaces_neutral_title(task: dict[str, Any], agreed: dict[str, Any]) -> bool:
    """Whether this row still shows the neutral title N-D9 gave it (pure). Its title
    was never merged, so there is no agreed title; Postgres's real title is pushed."""
    return task.get("source_type") in FORMERLY_NEUTRAL and "title" not in agreed


def pg_values(task: dict[str, Any], *, done: bool) -> dict[str, Any]:
    """The task's owned values in the form `notion_values` reads them back."""
    due = task.get("due_date")
    page = task.get("initiative_page_id")
    return {"title": title_for(task),
            "due": (due.date() if isinstance(due, datetime) else due).isoformat() if due else None,
            "initiative": [page] if page else [],
            "done": done,
            "dropped": task.get("status") == "dropped"}


def notion_values(page: dict[str, Any]) -> dict[str, Any]:
    """The owned values of a live To-Do row."""
    props = page.get("properties") or {}
    title = "".join(t.get("plain_text") or (t.get("text") or {}).get("content", "")
                    for t in (props.get("Task") or {}).get("title") or [])
    due = ((props.get("Due") or {}).get("date") or {}).get("start")
    rel = [r["id"] for r in (props.get("Initiative") or {}).get("relation") or []]
    return {"title": title, "due": due[:10] if due else None, "initiative": rel,
            "done": bool((props.get("Done") or {}).get("checkbox")),
            "dropped": bool((props.get("Dropped") or {}).get("checkbox"))}


def merge_field(pg: Any, notion: Any, agreed: Any, *, has_agreed: bool) -> str:
    """Which side's value to keep for one field (N-S17). Returns:

    - "agree": both sides already match;
    - "pull": take Notion's value. Notion changed since the last agreed value, or
      there is no agreed value yet. This includes both sides changing: Notion wins;
    - "push": take Postgres's value. Only Discord changed, so Discord fills the gap.
    """
    if pg == notion:
        return "agree"
    if not has_agreed or notion != agreed:
        return "pull"
    return "push"


def field_props(values: dict[str, Any], fields: tuple[str, ...] | list[str]) -> dict[str, Any]:
    """Notion properties for some owned fields."""
    out: dict[str, Any] = {}
    for f in fields:
        v = values[f]
        if f == "title":
            out["Task"] = {"title": rich_text(v)}
        elif f == "due":
            out["Due"] = {"date": {"start": v} if v else None}
        elif f == "initiative":
            out["Initiative"] = {"relation": [{"id": i} for i in v]}
        elif f == "dropped":
            out["Dropped"] = {"checkbox": bool(v)}
        else:
            out["Done"] = {"checkbox": bool(v)}
    return out


def fact_props(task: dict[str, Any]) -> dict[str, Any]:
    """The CoS-written columns: Source, Created, and CoS id, plus Minutes, Planned
    for, and Context for a daily-plan task (N7). Other tasks don't carry the plan
    columns, so their hash is unchanged."""
    if task.get("planned_for"):
        source: str | None = PLAN_SOURCE
    else:
        source = SOURCES.get(task.get("source_type") or "") or \
            (IMPORTED_SOURCE if task.get("imported") else None)
    out = {"Source": {"select": {"name": source} if source else None},
           "Created": {"date": _date(task.get("created_at"))},
           "CoS id": {"number": task["id"]}}
    if task.get("planned_for"):
        out["Minutes"] = {"number": task.get("plan_minutes")}
        out["Planned for"] = {"date": _date(task["planned_for"])}
        out["Context"] = {"rich_text": rich_text((task.get("plan_context") or "")[:2000])}
    return out
