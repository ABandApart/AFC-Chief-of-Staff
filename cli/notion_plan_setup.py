"""One-time Notion setup for the daily plan (`PRD-notion-integration.md` N7, N11).

    uv run python -m cli.notion_plan_setup --dry-run
    uv run python -m cli.notion_plan_setup

N7: adds the CoS-written columns Minutes, Planned for, and Context, and the Source
option `plan`, to the To-Do database, which N3 made before they existed. Then it
adds the "📋 Daily plan" heading and view to the current quarter's dashboard page,
under the "Needs your attention" callout; the daily loop keeps the view's dates
current.

N11: adds Dropped to To-Do; creates the Goals database beside To-Do, whose Tasks
relation adds To-Do's Goal column; adds Goals' Done rollup and Progress formula;
and creates the "📋 Today" page with its Goals, To-dos, and History views. Each
step is skipped when its object exists, so it is safe to re-run. Run as
barry-agent.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from agents._lib import db
from agents._lib.notion_client import NotionClient, NotionError, rich_text
from agents.notion import dashboard_schema as dash
from agents.notion import goals_schema as goals
from agents.notion import plan_daily
from agents.notion import todo_schema as todo

SYNC_TABLE = "notion_schema"


def todo_patch(props: dict[str, Any]) -> dict[str, Any]:
    """The properties to add to an existing To-Do data source (pure). Empty when
    nothing is missing."""
    patch: dict[str, Any] = {n: spec for n, spec in
                             {**todo.PLAN_PROPERTIES, **todo.N11_PROPERTIES}.items()
                             if n not in props}
    options = ((props.get("Source") or {}).get("select") or {}).get("options") or []
    if "Source" in props and todo.PLAN_SOURCE not in {o.get("name") for o in options}:
        keep = [{k: o[k] for k in ("id", "name", "color") if k in o} for o in options]
        patch["Source"] = {"select": {"options": [
            *keep, {"name": todo.PLAN_SOURCE, "color": "default"}]}}
    return patch


def goals_patch(props: dict[str, Any]) -> dict[str, Any]:
    """The computed Goals columns still missing (pure)."""
    return {n: spec for n, spec in goals.COMPUTED.items() if n not in props}


def _lookup(key: str) -> str | None:
    with db.connection() as conn:
        row = conn.execute("SELECT notion_page_id FROM notion_sync WHERE entity_table = %s "
                           "AND entity_id = %s", (SYNC_TABLE, key)).fetchone()
    return row[0] if row else None


def _record(key: str, notion_id: str) -> None:
    with db.connection() as conn:
        conn.execute(
            """
            INSERT INTO notion_sync (entity_table, entity_id, notion_page_id, last_pushed_at)
            VALUES (%s, %s, %s, now())
            ON CONFLICT (entity_table, entity_id)
            DO UPDATE SET notion_page_id = EXCLUDED.notion_page_id, last_pushed_at = now()
            """, (SYNC_TABLE, key, notion_id))


def _initiatives_source(client: Any, todo_source: str) -> str:
    """The Initiatives data source, read from To-Do's Initiative relation."""
    props = client.retrieve_data_source(todo_source).get("properties") or {}
    rel = (props.get("Initiative") or {}).get("relation") or {}
    if not rel.get("data_source_id"):
        raise RuntimeError("To-Do has no Initiative relation; run cli.notion_setup first")
    return rel["data_source_id"]


def ensure_goals_database(client: Any, root: str, todo_source: str, say: Any) -> str:
    """Create the Goals database under the root page if missing; add its computed
    columns. Returns its data source id."""
    database_id = _lookup(goals.SCHEMA_KEY)
    if not database_id:
        made = client.create_database(
            root, goals.DATABASE_TITLE,
            goals.properties(todo_source, _initiatives_source(client, todo_source)),
            description=goals.DESCRIPTION)
        database_id = made["id"]
        _record(goals.SCHEMA_KEY, database_id)
        say(f"NEW   created the {goals.DATABASE_TITLE!r} database (and To-Do's Goal column)")
    source = (client.retrieve_database(database_id).get("data_sources") or [{}])[0].get("id")
    if not source:
        raise RuntimeError("the Goals database has no data source")
    patch = goals_patch(client.retrieve_data_source(source).get("properties") or {})
    if patch:
        client.update_data_source(source, patch)
        say(f"NEW   added to Goals: {', '.join(patch)}")
    return source


def _view(client: Any, *, page_id: str, after: str, source: str, name: str,
          sorts: list[dict[str, Any]], key: str, say: Any) -> None:
    if _lookup(key):
        return
    view = client.create_view({
        "data_source_id": source, "name": name, "type": "table", "sorts": sorts,
        "configuration": {"type": "table"},
        "create_database": {"parent": {"type": "page_id", "page_id": page_id},
                            "position": {"type": "after_block", "block_id": after},
                            "show_data_source_title": False}})
    _record(key, view["id"])
    say(f"NEW   added the {name!r} view to the Today page")


def ensure_today_page(client: Any, root: str, goals_source: str, todo_source: str,
                      say: Any) -> str:
    """Create the Today page and its three views if missing. Returns the page id."""
    page_id = _lookup(goals.TODAY_KEY)
    if not page_id:
        page = client.request("POST", "/pages", {
            "parent": {"page_id": root},
            "icon": {"type": "emoji", "emoji": goals.TODAY_ICON},
            "properties": {"title": {"title": rich_text(goals.TODAY_TITLE)}}})
        page_id = page["id"]
        _record(goals.TODAY_KEY, page_id)
        say(f"NEW   created the {goals.TODAY_ICON} {goals.TODAY_TITLE} page")
    keys = (goals.GOALS_VIEW_KEY, goals.TASKS_VIEW_KEY, goals.HISTORY_VIEW_KEY)
    if all(_lookup(k) for k in keys):
        return page_id
    blocks = client.append_blocks(page_id, [
        dash.paragraph(goals.TODAY_INTRO), dash.heading("🎯 Goals"),
        dash.heading("✅ To-dos"), dash.heading("🗂️ History")])
    h_goals, h_tasks, h_history = (b["id"] for b in blocks[1:4])
    _view(client, page_id=page_id, after=h_goals, source=goals_source, name="Goals",
          sorts=[{"property": "Order", "direction": "ascending"}],
          key=goals.GOALS_VIEW_KEY, say=say)
    _view(client, page_id=page_id, after=h_tasks, source=todo_source, name="To-dos",
          sorts=[{"property": "Done", "direction": "ascending"},
                 {"property": "Task", "direction": "ascending"}],
          key=goals.TASKS_VIEW_KEY, say=say)
    _view(client, page_id=page_id, after=h_history, source=goals_source, name="History",
          sorts=[{"property": "Day", "direction": "descending"},
                 {"property": "Order", "direction": "ascending"}],
          key=goals.HISTORY_VIEW_KEY, say=say)
    say("TODO  by hand, once: group the To-dos view by Goal and the History view by Day; "
        "show Goal, Progress, Done, and Target in Goals, with Progress as a bar")
    return page_id


def main() -> int:
    parser = argparse.ArgumentParser(description="Set up Notion for the daily plan.")
    parser.add_argument("--dry-run", action="store_true", help="print the plan; write nothing")
    args = parser.parse_args()

    try:
        client = NotionClient.from_keychain()
        with db.connection() as conn:
            source = plan_daily._todo_source(client, conn)
        todo_db = _lookup(todo.SCHEMA_KEY)
        props = client.retrieve_data_source(source).get("properties") or {}
        patch = todo_patch(props)
        if not patch:
            print("OK    To-Do already has the plan columns, Dropped, and Source 'plan'")
        elif args.dry_run:
            print(f"PLAN  add to To-Do: {', '.join(patch)}")
        else:
            client.update_data_source(source, patch)
            print(f"NEW   added to To-Do: {', '.join(patch)}")
        root = (client.retrieve_database(todo_db).get("parent") or {}).get("page_id")
        if not root:
            raise RuntimeError("the To-Do database isn't under a page; can't place Goals")
        if args.dry_run:
            print("PLAN  add the 'Daily plan' heading and view to the dashboard if missing")
            print(f"PLAN  Goals database: {'exists' if _lookup(goals.SCHEMA_KEY) else 'create'}")
            print(f"PLAN  Today page: {'exists' if _lookup(goals.TODAY_KEY) else 'create'}")
            return 0
        goals_source = ensure_goals_database(client, root, source, print)
        ensure_today_page(client, root, goals_source, source, print)
        today = date.today()
        with db.connection() as conn:
            days = plan_daily.plan_days(conn, today) or [today]
        print(f"OK    {plan_daily.dashboard(client, db.connection, today, days, print)}")
        print(f"OK    {plan_daily.point_today(client, db.connection, today, print)}")
    except (RuntimeError, NotionError) as e:
        print(f"FAIL  {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
