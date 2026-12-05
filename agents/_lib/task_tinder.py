"""Task Tinder decision core (Phase 5) — the pending-candidate state machine.

Discovery (Tartt) and, later, capture/meeting agents write **pending**
`task_candidates`. The Task Tinder cog surfaces them in `#task-tinder` with
accept / decline / defer buttons; an **accept promotes** the candidate into a
`tasks` row. This is the round-trip Phase 4 exists to trial: does the
`task_candidates` shape hold up with a real producer, and does accept→task work.

Discord-free by design (like `_lib/approvals`): the pure status transitions and
the candidate→task field mapping live here and are unit-tested without a bot or
DB; the cog owns the Discord surface + the guarded writes.

**CPX-4 decision (operator, 2026-08-11).** Keep the two tables; an accept creates
a **`follow_up` (the chase-able commitment) and a `tasks` row linked to it**
(`tasks.follow_up_id`) — the build-order "done when" for Phase 5. The eval's
CPX-4 collapse is deferred; `followup_from_candidate` + `task_from_candidate` are
the one place it would change.
"""

from __future__ import annotations

from typing import Any

from psycopg.rows import dict_row

from agents._lib import db
from agents._lib.initiatives import LABEL_COLS

# Surface only reasonably-confident candidates (discovery ones are ≥0.55). Below
# this a candidate stays pending but isn't posted to #task-tinder.
MIN_CONFIDENCE = 0.5

# Days a deferred candidate is pushed out by default. Since N9 (N-D29) a deferral
# whose date has passed returns to `pending` (`resurface_deferred`).
DEFER_DAYS = 7

# action → the status it produces. A candidate must be `pending` to transition.
_ACTION_STATUS = {
    "accept": "accepted",
    "decline": "declined",
    "defer": "deferred",
}

# Only an accept promotes the candidate into a task; decline/defer do not.
PROMOTE_STATUSES = frozenset({"accepted"})


def next_status(current: str, action: str) -> str | None:
    """The new status for `action` if the candidate is still `pending`.

    Returns None if the candidate is already decided (the idempotent double-click
    no-op — the DB write enforces the same via `WHERE status='pending'`). Raises
    on an unknown action.
    """
    if current != "pending":
        return None
    if action not in _ACTION_STATUS:
        raise ValueError(f"unknown task-tinder action: {action!r}")
    return _ACTION_STATUS[action]


def followup_from_candidate(candidate: dict[str, Any], *, owner: str) -> dict[str, Any]:
    """Map an accepted `task_candidate` → the `follow_up` row to insert (pure).

    The follow_up is the chase-able commitment (fresh escalation, no source
    meeting for a discovery candidate). The task links to it.
    """
    return {
        "owner": owner,
        "action": candidate["proposed_action"],
        "status": "open",
        "escalation_level": 0,
    }


def task_from_candidate(
    candidate: dict[str, Any], *, owner: str, follow_up_id: int
) -> dict[str, Any]:
    """Map an accepted `task_candidate` → the `tasks` row to insert (pure).

    Linked to its `follow_up` (`follow_up_id`); `source_candidate_id` keeps the
    provenance link back to the candidate. The card's initiative and due date
    carry over (`PRD-notion-integration.md` N3).
    """
    return {
        "title": candidate["proposed_action"],
        "description": candidate.get("evidence_text"),
        "owner": owner,
        "source_candidate_id": candidate["id"],
        "status": "open",
        "follow_up_id": follow_up_id,
        "okr_initiative_id": candidate.get("okr_initiative_id"),
        "due_date": candidate.get("due_date"),
    }


# --- DB reads/writes (runtime; the cog calls these off the event loop) --------

_CANDIDATE_COLS = ("id, proposed_action, source_type, source_ref, evidence_text, confidence, "
                   "okr_initiative_id, due_date")
# Same columns, qualified with the `tc` alias for the content_items join in
# list_undelivered (both tables have an `id`, so the list query must qualify).
_CANDIDATE_COLS_Q = ", ".join(f"tc.{c.strip()}" for c in _CANDIDATE_COLS.split(","))

# Owned by the bespoke outreach re-score cog (O2, `outreach_rescore.STALE_SOURCE_TYPE`),
# NOT the generic Task Tinder card — the stale-signal re-check needs an S4/S5 modal,
# not a Work/Snooze/Dismiss card. Excluded from both queries so the two cogs never
# both post the same candidate. (Literal, not an import, to keep this lib leaf-level.)
_OUTREACH_RESCORE = "outreach_stale_signal"


def list_undelivered(min_confidence: float = MIN_CONFIDENCE) -> list[dict[str, Any]]:
    """Pending candidates (≥ min_confidence) not yet posted to #task-tinder.

    Left-joins `content_items` on `content_node = source_ref` to carry the stored
    source URL as `source_url`. The join resolves for content `discovery`
    candidates (their `source_ref` is a `content_items.content_node`); other
    source types leave `source_url` NULL, and the card renders without a link
    (`PRD-tasktinder-refinements.md` Increment 2). Also carries the initiative
    label columns (`initiatives.LABEL_COLS`, N3).
    """
    with db.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {_CANDIDATE_COLS_Q}, ci.url AS source_url, {LABEL_COLS} "
            "FROM task_candidates tc "
            "LEFT JOIN content_items ci ON ci.content_node = tc.source_ref "
            "LEFT JOIN okr_initiatives i ON i.id = tc.okr_initiative_id "
            "WHERE tc.status = 'pending' AND tc.discord_message_id IS NULL "
            "AND tc.source_type <> %s AND tc.confidence >= %s "
            "ORDER BY tc.confidence DESC, tc.created_at",
            (_OUTREACH_RESCORE, min_confidence),
        )
        return cur.fetchall()


def card_row(candidate_id: int) -> dict[str, Any] | None:
    """One posted, still-pending candidate with everything `build_card` shows, so
    the card can be redrawn after `/initiative` (N3). None once it is decided."""
    with db.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {_CANDIDATE_COLS_Q}, tc.discord_message_id, ci.url AS source_url, "
            f"{LABEL_COLS} FROM task_candidates tc "
            "LEFT JOIN content_items ci ON ci.content_node = tc.source_ref "
            "LEFT JOIN okr_initiatives i ON i.id = tc.okr_initiative_id "
            "WHERE tc.id = %s AND tc.status = 'pending'",
            (candidate_id,),
        )
        return cur.fetchone()


def list_pending_posted() -> list[dict[str, Any]]:
    """Pending candidates already posted (views to re-attach on bot restart)."""
    with db.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, discord_message_id FROM task_candidates "
            "WHERE status = 'pending' AND discord_message_id IS NOT NULL "
            "AND source_type <> %s ORDER BY created_at",
            (_OUTREACH_RESCORE,),
        )
        return cur.fetchall()


def mark_posted(candidate_id: int, discord_message_id: int) -> None:
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE task_candidates SET discord_message_id = %s WHERE id = %s",
            (str(discord_message_id), candidate_id),
        )


def count_pending(min_confidence: float = MIN_CONFIDENCE) -> int:
    """Count of surfaced pending candidates (for the briefing line)."""
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT count(*) FROM task_candidates "
            "WHERE status = 'pending' AND confidence >= %s",
            (min_confidence,),
        )
        return cur.fetchone()[0]


def decide(candidate_id: int, action: str, *, defer_until: Any = None) -> dict[str, Any] | None:
    """Atomically transition a `pending` candidate; the idempotency gate.

    `WHERE status='pending'` is the authority — a second click updates zero rows
    and returns None (the no-op). On success returns `{status, candidate}` where
    `candidate` is the row (so an accept can be promoted). Defer stamps
    `deferred_until`: `defer_until` if given (a Notion card row, N9), else
    today + DEFER_DAYS.
    """
    new_status = _ACTION_STATUS.get(action)
    if new_status is None:
        raise ValueError(f"unknown task-tinder action: {action!r}")
    if action == "defer" and defer_until is not None:
        deferred, params = "%s::date", (new_status, defer_until, candidate_id)
    elif action == "defer":
        deferred, params = "now()::date + %s", (new_status, DEFER_DAYS, candidate_id)
    else:
        deferred, params = "NULL", (new_status, candidate_id)
    with db.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"UPDATE task_candidates SET status = %s, decided_at = now(), "
            f"deferred_until = {deferred} "
            f"WHERE id = %s AND status = 'pending' RETURNING {_CANDIDATE_COLS}",
            params,
        )
        row = cur.fetchone()
    return None if row is None else {"status": new_status, "candidate": row}


def promote(candidate: dict[str, Any], *, owner: str) -> dict[str, int]:
    """Create the follow_up + linked task for an accepted candidate (one txn)."""
    fu = followup_from_candidate(candidate, owner=owner)
    with db.connection() as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute(
            "INSERT INTO follow_ups (owner, action, status, escalation_level) "
            "VALUES (%(owner)s, %(action)s, %(status)s, %(escalation_level)s) "
            "RETURNING id",
            fu,
        )
        follow_up_id = cur.fetchone()[0]
        task = task_from_candidate(candidate, owner=owner, follow_up_id=follow_up_id)
        cur.execute(
            "INSERT INTO tasks (title, description, owner, source_candidate_id, "
            "                   status, follow_up_id, okr_initiative_id, due_date) "
            "VALUES (%(title)s, %(description)s, %(owner)s, %(source_candidate_id)s, "
            "        %(status)s, %(follow_up_id)s, %(okr_initiative_id)s, %(due_date)s) "
            "RETURNING id",
            task,
        )
        task_id = cur.fetchone()[0]
    return {"task_id": task_id, "follow_up_id": follow_up_id}


def create_operator_task(*, title: str, owner: str, due_date: Any, okr_initiative_id: int | None,
                         completed: bool) -> dict[str, Any]:
    """Create the follow_up + task for a row the operator added by hand in the Notion
    To-Do database (N-S17). It skips the card, like an accept the operator already
    made. It lives here so this module stays the only writer of `tasks` rows
    (`tests/test_tasks_checklist_separation.py`). Returns `task_id`, `follow_up_id`,
    and the task's `created_at`."""
    status = "completed" if completed else "open"
    with db.connection() as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute(
            "INSERT INTO follow_ups (owner, action, status, escalation_level, completed_at) "
            "VALUES (%s, %s, %s, 0, CASE WHEN %s THEN now() END) RETURNING id",
            (owner, title, status, completed))
        follow_up_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO tasks (title, owner, status, follow_up_id, okr_initiative_id, "
            "                   due_date, completed_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, CASE WHEN %s THEN now() END) "
            "RETURNING id, created_at",
            (title, owner, status, follow_up_id, okr_initiative_id, due_date, completed))
        task_id, created_at = cur.fetchone()
    return {"task_id": task_id, "follow_up_id": follow_up_id, "created_at": created_at}


def create_plan_task(*, plan_item_id: int, title: str, owner: str, due_date: Any,
                     okr_initiative_id: int | None, description: str | None,
                     unit: int = 1) -> int | None:
    """Create the follow-up and task for one unit of a daily-plan item (N7, N11) and
    link it through `plan_units`, in one transaction. The follow-up has no deadline,
    so plan tasks don't count toward Follow-ups closed on time (N-D15). Returns the
    task id, or None if that unit already has a task (a second run the same day).
    It lives here so this module stays the only writer of `tasks` rows."""
    with db.connection() as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT id FROM plan_items WHERE id = %s FOR UPDATE", (plan_item_id,))
        if cur.fetchone() is None:
            return None
        cur.execute("SELECT 1 FROM plan_units WHERE plan_item_id = %s AND unit = %s",
                    (plan_item_id, unit))
        if cur.fetchone() is not None:
            return None
        cur.execute(
            "INSERT INTO follow_ups (owner, action, status, escalation_level) "
            "VALUES (%s, %s, 'open', 0) RETURNING id", (owner, title))
        follow_up_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO tasks (title, description, owner, status, follow_up_id, "
            "                   okr_initiative_id, due_date) "
            "VALUES (%s, %s, %s, 'open', %s, %s, %s) RETURNING id",
            (title, description, owner, follow_up_id, okr_initiative_id, due_date))
        task_id = cur.fetchone()[0]
        cur.execute("INSERT INTO plan_units (plan_item_id, unit, task_id) VALUES (%s, %s, %s)",
                    (plan_item_id, unit, task_id))
    return task_id


# An outreach touch's task (N8). Its candidate is created already accepted, so the
# To-Do sync gives it Source `outreach` and the Task Tinder queue never shows it.
OUTREACH_TOUCH_SOURCE = "outreach_touch"


def create_outreach_task(*, touch_id: int, title: str, owner: str, due_date: Any,
                         evidence: str) -> int | None:
    """Create the accepted candidate, follow-up, and task for one outreach touch
    (N8, N-D17), in one transaction. The follow-up has no deadline (N-D18), so
    outreach tasks don't count toward Follow-ups closed on time. Returns the task
    id, or None if the touch already has a task (a re-run) or doesn't exist. It
    lives here so this module stays the only writer of `tasks` rows."""
    ref = f"touch:{touch_id}"
    with db.connection() as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT id FROM outreach_touches WHERE id = %s FOR UPDATE", (touch_id,))
        if cur.fetchone() is None:
            return None
        cur.execute("SELECT 1 FROM task_candidates WHERE source_type = %s AND source_ref = %s",
                    (OUTREACH_TOUCH_SOURCE, ref))
        if cur.fetchone() is not None:
            return None
        cur.execute(
            "INSERT INTO task_candidates (proposed_action, source_type, source_ref, "
            "                             evidence_text, confidence, status, decided_at, "
            "                             due_date) "
            "VALUES (%s, %s, %s, %s, 1.0, 'accepted', now(), %s) RETURNING id",
            (title, OUTREACH_TOUCH_SOURCE, ref, evidence, due_date))
        candidate_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO follow_ups (owner, action, status, escalation_level) "
            "VALUES (%s, %s, 'open', 0) RETURNING id", (owner, title))
        follow_up_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO tasks (title, description, owner, source_candidate_id, status, "
            "                   follow_up_id, due_date) "
            "VALUES (%s, %s, %s, %s, 'open', %s, %s) RETURNING id",
            (title, evidence, owner, candidate_id, follow_up_id, due_date))
        return cur.fetchone()[0]


# --- Task Tinder cards in the Notion To-Do database (N9 I1) ---------------------


def set_card_fields(candidate_id: int, *, title: str, due_date: Any,
                    okr_initiative_id: int | None) -> None:
    """Take a card row's Task, Due, and Initiative into the undecided candidate, so
    an accept promotes what the operator edited in Notion."""
    with db.connection() as conn:
        conn.execute(
            "UPDATE task_candidates SET proposed_action = %s, due_date = %s, "
            "okr_initiative_id = %s WHERE id = %s AND status IN ('pending', 'deferred')",
            (title, due_date, okr_initiative_id, candidate_id))


def reopen_deferred(candidate_id: int) -> bool:
    """Return a deferred candidate to `pending`, so it can be decided again."""
    with db.connection() as conn:
        row = conn.execute(
            "UPDATE task_candidates SET status = 'pending', deferred_until = NULL "
            "WHERE id = %s AND status = 'deferred' RETURNING id", (candidate_id,)).fetchone()
    return row is not None


def resurface_deferred(today: Any) -> list[int]:
    """Return every deferral whose date has come to `pending` (N-D29). Before N9 a
    deferred card never came back."""
    with db.connection() as conn:
        rows = conn.execute(
            "UPDATE task_candidates SET status = 'pending', deferred_until = NULL "
            "WHERE status = 'deferred' AND deferred_until <= %s RETURNING id",
            (today,)).fetchall()
    return [r[0] for r in rows]
