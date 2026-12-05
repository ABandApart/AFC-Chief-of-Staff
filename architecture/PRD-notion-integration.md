# Notion integration: OKR master, initiatives, to-dos, dashboard, Tartt review, writing — PRD & Build Spec

<doc:meta>
  <doc:theme>Notion as the operator's planning and writing surface; Postgres keeps everything the agents compute</doc:theme>
  <doc:owner>Barry Baldwin</doc:owner>
  <doc:status>Rev 2.6, 2026-12-05: N11 (discrete daily to-dos, goals, and voice access) specified and accepted with the defaults (N-S22). DRAFT rev 2, 2026-10-16 — revised to the operator's vision of 2026-10-16 (initiatives tier, Notion master OKR document, to-do push, writing workflow, build order). N1 BUILT 2026-10-16 (branch `notion-integration`) and verified live 2026-10-28 (`cli.notion_check` PASS). N2 setup RUN live 2026-10-28 with the Q4 seed; N2 OKR pull BUILT and LIVE 2026-10-28 (`agents/notion/okr_pull.py`, migration 0033 applied; merged to `main` and loop `notion-okr-pull` enabled, first scheduled run 16:30). N3 BUILT 2026-10-28 (migration 0034 applied), merged to `main` and loop `notion-todo-sync` enabled 2026-10-28; smoke test passed 2026-10-29. **N1, N2, and N3 complete.** N4 BUILT 2026-10-29 (branch `notion-integration`; migration 0035 applied; loop `notion-dashboard-push` shipped disabled), not yet deployed. N4 deployed 2026-11-10 (merged to `main` @ `f41eaf9`, loop enabled). N5–N6 not started. Rev 2.2, 2026-11-11: N7 (daily plan) specified, accepted (N-S18), BUILT, set up live, and merged to `main` 2026-11-11 (migration 0037 applied; 145 plan items imported; loop `notion-plan-daily` enabled, first run Mon Nov 16 06:00). Rev 2.5, 2026-11-17: N10 (OKR pages and browser research) specified, accepted (N-S21), and BUILT on branch `notion-n10`; the 26 OKR narratives are drafted in Notion. Rev 2.4, 2026-11-12: N9 (off Discord) specified, revised, accepted (N-S20), BUILT, set up in Notion, merged to `main`, and `notion-inputs-sync` enabled 2026-11-17 (no migration). Rev 2.3, 2026-11-12: N8 (outreach leads in Notion, and a wider intake) specified, accepted (N-S19), and BUILT, merged to `main`, and loops enabled 2026-11-12 (migrations 0038 and 0039 applied; Leads columns added; T03/T07 copy approved); it reverses containment for outreach targets and drops funding stage as an outreach criterion, by operator decision. Rev 2.1, 2026-10-28: N4 spec completed after review (metric registry, scoring, `okr_snapshots`, one-way relations, quarter rollover); N2 known gaps recorded. N-D8…N-D12 settled 2026-10-16; N-D13 (status thresholds) settled 2026-10-28.</doc:status>
  <doc:depends_on>`15-okrs-q4-2026.md`, `PRD-outcome-attribution.md`, `PRD-phase-4-discovery.md`, `PRD-tasktinder-refinements.md`, `80-telemetry-layer.md` (Higgins), `25-target-state.md` (B2, B3), `ADR-0001` (API boundary)</doc:depends_on>
  <doc:supersedes>rev 1 (2026-10-05), which kept Postgres as the system of record for KR definitions</doc:supersedes>
</doc:meta>

## TL;DR

Notion becomes the operator's surface for **planning** and **writing**:

1. **Master OKR document.** Objectives, Key Results, and Initiatives are defined in Notion, in three linked databases. The CoS reads them. Each KR names a metric the CoS computes from Postgres.
2. **Initiatives on Task Tinder.** Every Task Tinder card and task can carry one initiative, set with a new `/initiative` slash command. A new `/todo` command posts a manual to-do as a Task Tinder card, so the operator still decides whether it's a priority now.
3. **To-do list.** Accepted tasks are pushed to a Notion To-Do database. Ticking **Done** in Notion completes the task in the CoS.
4. **Dashboard.** A Notion page shows Objectives → Key Results → Initiatives, with KR values computed from Postgres. Higgins posts a short Discord summary that links to it.
5. **Tartt review.** The top 10 articles per day go to a Content Review database. The operator marks each Keep, Dismiss, or Research this.
6. **Writing.** Long-form newsletter pieces live in an Articles database, one page per article, with every draft under its own toggle heading. The operator drafts with Claude in claude.ai or the desktop app through the Notion connector. The CoS builds no code for the drafting loop itself.
7. **Daily plan (N7, rev 2.2).** A multi-week plan written in Notion is imported once. Each weekday morning the CoS turns that day's items into tasks, carries forward unfinished ones, shows the last five plan days on the dashboard, and posts a summary to #tasks. This replaces a routine that ran outside the CoS.
8. **Outreach leads (N8, rev 2.3).** Each outreach target is a row in the Leads database, with company background, stage, last contact, and its current message, refreshed each morning. The operator sets Status there, and starts a sequence by setting Start on.
9. **Off Discord (N9, rev 2.4).** Task Tinder (as a Decision field in To-Do), Gate 0, re-scoring, outreach defers, outcomes, capture, feeds, the morning briefing, and alerts move to Notion. Only the #approvals gate (B2) stays on Discord.
10. **OKR pages and browser research (N10, rev 2.5).** Every objective, KR, and initiative page carries a live Now callout and a narrative of its goal, steps, process, and metrics. The research agent can read LinkedIn and other login-walled pages through the operator's Chrome, within strict limits.
11. **Discrete to-dos and voice (N11, rev 2.6).** Each plan line with a count becomes a goal plus one task per unit, so partial progress shows. A fixed Today page shows goals with live progress and today's tasks. Any Claude with the Notion connector can add, drop, and postpone to-dos by voice.

**Build order (operator, 2026-10-16):** N1 foundation → N2 master OKR document → N3 Task Tinder updates → N4 dashboard → **N6 writing → N5 Tartt review**. Time-to-value decides the tail: writing is mostly setup and is usable in days. N7 (added 2026-11-11) is proposed ahead of N5 and N6, because the plan it serves starts Mon Nov 16. N8 (added 2026-11-12) follows N7, and N9 (added 2026-11-12) follows N8.

## Problem

- **The OKRs have no place to live or evolve.** They exist only as a markdown draft (`15-okrs-q4-2026.md`). Changing a target means editing a file.
- **Tasks are not tied to goals.** 16 accepted tasks and 115 pending candidates (2026-10-16) carry no link to any objective. Nothing shows whether daily work moves a KR.
- **There's no manual to-do path.** `task_candidates.source_type` holds only `discovery`, `outreach_stale_signal`, and `inbound_lead`. The operator can't add their own to-do through Discord.
- **Tartt has no feedback loop.** 246 `content_items`, 0 with `engaged_at` (2026-10-05).
- **Writing has no home.** The newsletter (The Adaptive) is outside the content pipeline (`60-content-pipeline.md` non-goals). Drafts live wherever they were last typed.

## S1. Outcome

When N1–N7 are done:

1. **Master OKRs:** a KR or initiative added or edited in Notion appears in the CoS (`/initiative` type-ahead and the dashboard) within 15 minutes. A KR whose Metric the CoS can't compute is flagged in Discord #system, not silently shown as zero.
2. **Initiatives:** every Task Tinder card and every #tasks checklist line shows its initiative, or "Unassigned". `/initiative` sets or changes it, with type-ahead over active initiatives.
3. **To-dos:** within 5 minutes of accepting a card (including a `/todo` card), it is a row in the Notion To-Do database. Within 15 minutes of ticking Done in Notion, `tasks.status = 'completed'`, and the #tasks checklist no longer lists it. A task checked off in #tasks shows Done in Notion within 5 minutes, unless Done was also changed in Notion (N-S16, N-S17). Within 5 minutes of editing a row's Task, Due, or Initiative in Notion, Postgres has the edit, and nothing overwrites it (N-S17). All 16 tasks accepted before N3 are in Notion as Unassigned.
4. **Dashboard:** every Monday by 07:15, the dashboard shows each KR's value, target, progress, and status, matching `kr_metrics` at that time. Under each KR, it lists that KR's initiatives with their open and done to-do counts. Higgins has posted the Discord summary with the page link.
5. **Tartt:** each day by 06:30, the day's top 10 articles by `interest_score` are in Content Review. A Decision set in Notion reaches `content_items` within 20 minutes.
6. **Writing:** each article has exactly one page. The page's header block names the latest draft and its status. Each draft sits under a toggle H2 that carries its revision number. Claude in claude.ai can read an article page and add a new draft that follows this convention, using only the instructions page.
7. **Containment:** no evidence text, sent or received email body, or meeting transcript text reaches Notion, and no prospect data except the outreach target fields N8 lists. *Amended by N8 (operator, 2026-11-12): outreach targets and their current templated message are copied to Leads, and outreach and inbound to-dos use real titles.*
8. **Daily plan:** by 06:05 each plan weekday, that day's plan items are open tasks with due date today. Every unfinished non-standing item from earlier days has moved to today. Within 5 minutes they're in the To-Do database and #tasks. The dashboard's Daily plan view shows the prior four plan days and today, and #tasks has the 3-line summary.
9. **Outreach leads:** by 06:30 each day, every outreach target is a Leads row whose fields match Postgres. A Status, Stage, Function state, or Start on set in Notion by 05:30 is in Postgres that morning. A ready candidate whose Start on is today is `in_sequence`, with its task in To-Do and its message in Leads. No gate requires a funding stage, and Gate 0 shows every verified discovery that passed its checks.
10. **Off Discord:** every required operator step except a B2 approval can be done in Notion. A Decision set on a To-Do card row, or an Outcome, Capture, or Source row, reaches Postgres at the next morning's run. A Gate 0, re-score, Parked, or touch-defer change made in Leads or To-Do by 05:30 takes effect that morning. Each day's briefing is a Notion page by 06:05. An urgent alert reaches the operator's phone as a Notion mention.
11. **OKR pages and browser research:** after each Monday push, every OKR page's Now callout matches the dashboard. The research agent uses LinkedIn on most firms it researches, never exceeds its daily LinkedIn limits, and stops at any checkpoint.
12. **Discrete to-dos and voice:** by 06:05 each plan weekday, each of the day's plan lines is a Goal with Target = its count and that many open unit tasks, and the Today page shows them. Ticking a unit shows in the goal's progress at once. A to-do added, dropped, or postponed through Claude on the phone or a Mac is right in Notion within a minute and in Postgres within 5 minutes, and a dropped or trashed row stays gone.

## Architecture

### Systems of record

Rev 1 kept every system of record in Postgres. Rev 2 deliberately moves **three things the operator authors** to Notion. Everything the agents compute stays in Postgres.

| Data | System of record | The other side |
|---|---|---|
| Objective, KR, and initiative definitions and KR targets | **Notion** master OKR databases | Postgres cache (`okr_*` tables), read-only, refreshed by polling |
| KR current values and history | Postgres (`_lib/kr_metrics.py`, `okr_snapshots`) | Notion dashboard, read-only mirror |
| **Task content: title, due date, initiative, completion** | **Notion To-Do** (N-S17, 2026-11-10) | Postgres `tasks`, a cache the CoS reads. Discord changes (`/initiative`, the #tasks Done button) reach Notion only where Notion didn't change that field |
| Task existence and source | Postgres `tasks` for accepted cards; a row added in Notion becomes a task (N-S17) | Notion To-Do Source, Created, and CoS id, written by the CoS |
| Article decision (Keep, Dismiss, Research this) | Notion Content Review `Decision` (input) | Postgres `content_items.engagement_type` (record) |
| Article metadata, score, summary | Postgres `content_items` | Notion Content Review, mirror |
| Outreach target status after first contact, Start on, and (while `candidate`) Stage and Function state | **Notion Leads** (N8), pulled daily | Postgres `outreach_targets`, which also takes CoS status changes; on a conflict Notion wins |
| Outreach target company, contact, touches, packets | Postgres | Notion Leads, daily mirror (N8) |
| Task Tinder decisions (Accept, Decline, Defer) | **Notion To-Do** Decision on card rows (N9), pulled daily | Postgres `task_candidates` |
| Gate 0 reviews, S4/S5 re-scores, Parked | **Notion Leads** (N9), pulled daily | Postgres `outreach_discoveries`, `outreach_targets` |
| Outcomes, Capture notes, feeds and interests | **Notion** Outcomes, Capture, Sources (N9), imported | Postgres `outcomes`, the graph, `sources` |
| **Article drafts** | **Notion Articles pages** | None. The CoS doesn't copy drafts. |

**Why this still fits ADR-0001.** ADR-0001 rejects bidirectional sync of the *same* data between two stores. Here each field has exactly one owner. Notion owns definitions, task content, and drafts. Postgres owns everything computed. Task content is the one place both sides can change a field, and the rule there is fixed: Notion is the owner, and a Discord change is applied only when Notion hasn't changed that field since the last sync (N-S17). So the two systems never disagree about who is right.

### Components

| Component | Responsibility |
|---|---|
| `agents/_lib/notion_client.py` | Thin stdlib `urllib` REST client, matching `granola_client.py` (see N1 build notes). Token from keychain `notion-api-token`. Retries on 429 and 529 honoring `Retry-After`. Budget of about 3 requests/second. |
| `notion_sync` table | Maps `(entity_table, entity_id)` to `notion_page_id`. Stores `content_hash` (to skip unchanged pushes), `last_pushed_at`, and `last_pulled_at`. |
| `agents/notion/okr_pull.py` | Polls the master OKR databases into `okr_objectives`, `okr_key_results`, and `okr_initiatives`. |
| `agents/notion/publish.py` | Pushes the To-Do, dashboard, and Content Review projections. Idempotent via `notion_sync`. |
| `agents/notion/pull.py` | Polls To-Do `Done` and Content Review `Decision` changes. |
| `loops/notion-<job>.md` | Scheduler entries, one manifest per job because the loader allows one command per manifest (N2 build notes). N2: `notion-okr-pull`. OKR pull and Done/Decision pull every 15 minutes. To-do push every 5 minutes, plus immediately on accept (best effort). Dashboard push Monday 07:00, attention refresh daily 07:00, Tartt push daily 06:15. |
| `agents/notion/plan_daily.py` | N7: each weekday, carries forward unfinished plan tasks, creates the day's tasks, sets the Daily plan view's dates, and posts the #tasks summary. `cli.notion_plan_import` loads a plan page into `plans` and `plan_items`. |
| `agents/notion/leads_sync.py` | N8: `pull` (05:30) applies Leads edits and starts scheduled sequences; `push` (06:20) mirrors every outreach target to Leads. |
| `agents/notion/inputs_sync.py` | N9: daily, Task Tinder card rows in To-Do, Outcomes and Capture imports, and the Sources merge. Gate 0, re-score, Parked, and defers ride the N8 Leads loops; the Briefing page is written by `morning-briefing`. |
| `_lib/kr_metrics.py` | The single implementation of every metric, keyed by metric id. Higgins and the dashboard both read it. |

Every loop run writes an `agent_runs` row (`agent_name='notion-sync'`, `usd_cost=0`), so KR4.2 counts it and Ted watches it.

---

## N1 — Foundation

**Outcome:** `uv run python -m cli.notion_check` authenticates as barry-agent and lists the pages shared with the integration. `notion_sync` exists and is owned by `barry_agent`.

- Create a Notion **internal integration** with Read, Update, and Insert content capabilities. Share only the parent page "AFC Richmond Chief-of-Staff".
- Keychain item `notion-api-token`, stored as a human step in barry-agent's GUI session. Add it to `scripts/keychain_setup.sh` and `scripts/keychain_verify.sh`.
- Migration: `notion_sync`.
- `notion_client.py` with pure unit tests: request shaping, 429 backoff, hash stability.

**Verification:** `cli.notion_check` succeeds. Unit tests pass. `verify_schema.sql` lists `notion_sync`.

**Build notes (2026-10-16):**
- **Deviation — `urllib`, not `httpx`.** Every API client in the repo uses stdlib `urllib` (`granola_client.py`, `apollo.py`, `briefing/run.py`), and `httpx` is not a runtime dependency. The spec followed the repo, not the reverse.
- **Version pinned: `Notion-Version: 2026-03-11`**, confirmed latest against developers.notion.com on 2026-10-16. It removes `archived` in favor of `in_trash` (affects the N5 cull) and replaces block `after` with a `position` object that supports `start` (affects N6).
- **Limits confirmed:** 180 requests/minute (about 3/s) per connection on non-Business plans. 429 *and* 529 carry `Retry-After`. 100 elements per array. 2000 characters per rich-text item.
- **Search** filters on `page` or `data_source` (the 2025-09-03 split). `cli.notion_check` lists both.
- **Done:** `notion_client.py` (18 unit tests), `cli/notion_check.py`, migration 0032 (scratch-tested, applied to `aiadaptive_cos`; `verify_schema.sql` clean for it), `notion-api-token` added to both keychain scripts.
- **Pending:** run `uv run python -m cli.notion_check` as barry-agent once the token is stored.

## N2 — Master OKR document

**Outcome:** S1.1.

**Notion side.** A page "OKRs — Master" with three databases. The operator owns all fields.

| Database | Properties |
|---|---|
| **Objectives** | Name (title), Quarter (select, e.g. `2026-Q4`), Order (number), Status (Active / Retired) |
| **Key Results** | Name (title), Objective (relation, limit 1), **Metric** (select from the fixed list below), Target (number), Unit (select: count, $, %, hours), Direction (Higher is better / Lower is better), Manual value (number, used only when Metric = `manual`), Status (Active / Retired) |
| **Initiatives** | Name (title), Key Result (relation, **limit 1** — operator, 2026-10-16), Status (Active / Paused / Done), Owner (person, optional) |

**Metric list.** The Metric select offers only the ids `kr_metrics.py` implements, so picking from the list can't produce a typo. Notion still lets an editor type a new option into a select, so `okr_pull` must reject unknown ids (below). The first list comes from `15-okrs-q4-2026.md` §1:

`engagements_signed`, `median_engagement_value`, `project_to_maintenance_rate`, `cold_sequences_live`, `touches_on_schedule_rate`, `sequences_completed`, `conversations_opened`, `calls_booked`, `proposals_sent`, `followups_on_time_rate`, `agent_run_success_rate`, `llm_spend_month`, and `manual`.

Metrics with no data source yet (selling hours, reply time, recurring pains) are **not** in the list until their gaps close. Those KRs use `manual`.

**CoS side.**
- Migration: `okr_objectives`, `okr_key_results`, and `okr_initiatives`. Each is keyed by `notion_page_id`, holds the Notion fields, and has `archived_at` (set when the page disappears or is retired). Owned by `barry_agent`.
- `okr_pull.py` upserts all three each cycle. A KR with no Objective, an initiative with no KR, or a Metric id unknown to the running code posts one #system message per offending page per day.
- `15-okrs-q4-2026.md` becomes the history of how the Q4 OKRs were chosen, plus the gap analysis. Its targets are entered into Notion once at N2 setup.

**Verification:**
1. Pure tests: Notion property → row mapping; validation flags for each malformed case; archive on disappearance.
2. Runtime: add an initiative in Notion, and within one cycle it appears in `okr_initiatives`. Retire it, and `archived_at` is set.

**Build notes — setup command (2026-10-16):**
- `cli.notion_setup` (logic in `agents/notion/setup.py`, schema in `agents/notion/okr_schema.py`) creates the page "OKRs — Master" under the shared root, then Objectives, Key Results, and Initiatives in link order. Relations are two-way. The reverse sides are renamed to "Key Results" (on Objectives) and "Initiatives" (on Key Results).
- **Idempotent and non-destructive:** it creates only what's missing. An existing database is never edited: a missing property is reported as DRIFT and the command exits 1. `--dry-run` only reads.
- **Ids** are recorded in `notion_sync` with `entity_table = 'notion_schema'` (keys `okr_master_page`, `okr_objectives`, `okr_key_results`, `okr_initiatives`), not in a repo file, so the runtime checkout stays clean.
- **`--seed-q4`** enters the 4 objectives and 16 KRs from `15-okrs-q4-2026.md` §1, only into an empty Objectives database. Two targets are left blank on purpose: Cold sequences live (the cap changed to 150) and LLM spend per month (no budget yet). Selling hours, reply time, recurring pains, and the product spec use `manual`.
- **Confirmed against the API reference (2026-10-16):** databases are created with `initial_data_source.properties`, rows use parent `data_source_id`, and relations reference a `data_source_id`. **The API can't set a relation's "limit 1 page"**, so the command prints it as a manual step. The OKR pull must still reject a page with more than one link.
- **Tests:** 21 in `tests/test_notion_setup.py` against a fake workspace (fresh, re-run, dry run, drift, root missing or ambiguous, seed, and schema), plus 4 client endpoint tests.
- **Verified live 2026-10-28** (barry-agent, `PHASE-NOTION-N1.md` A4): page, three databases, both reverse-relation renames, 4 `notion_sync` ids, and the Q4 seed; a second run changed nothing. The two relation limits are still a manual step (H5).
- **Known gaps (review, 2026-10-28), closed 2026-10-28:**
  - A seed that failed partway couldn't be resumed. `--resume-seed` now creates only the seed objectives and KRs whose names are missing, linked to the existing objectives. Plain `--seed-q4` still refuses a non-empty database, because names the operator has edited can't be matched safely, and its SKIP line points to `--resume-seed`.
  - The drift check compared property names only. It now also reports a select option the spec requires and the database lacks (for example, a Metric id added to `METRICS` later). Options the operator added are not drift.

**Build notes — OKR pull (2026-10-28):**
- **Migration 0033** (applied to `aiadaptive_cos`; `verify_schema.sql` updated, 39 tables): `okr_objectives`, `okr_key_results`, `okr_initiatives`, each keyed by `notion_page_id` with a BIGSERIAL `id` for N3 and N4 to reference. Owned by `barry_agent`.
- **`agents/notion/okr_pull.py`** reads all three databases each cycle and upserts them in one transaction, parents first. KR → objective and initiative → KR links resolve to row ids.
- **Deviation — malformed pages are cached, not dropped.** The spec says `okr_pull` "rejects" a page with more than one link. A rejected page is stored with the reason in `problem`, and consumers read only `problem IS NULL AND archived_at IS NULL`. Dropping it instead would make a broken page look deleted. Problems: no link, more than one link, a link outside the linked database, a blank or unknown Metric, and a blank or malformed Quarter (`YYYY-Qn`, any year, per the rev 2.1 rollover rule).
- **Notices:** due pages are batched into one #system message per cycle, at most once per page per day (`problem_notified_on`, local date), and only marked notified when Discord accepts the post. Fixing a page clears both columns.
- **Archiving:** `archived_at` is set when a page leaves its database and, for Objectives and KRs, when Status is Retired. It clears when the page returns. Initiatives keep Paused and Done as statuses, because N3 shows them on linked tasks.
- **Deviation — run ledger.** Each run writes its `agent_runs` row through `agents/notion/ledger.py`, not `runs.agent_run`. That wrapper runs the LLM spend breaker, which would stop a free loop whenever system spend crossed $25/day.
- **Deviation — one manifest per job:** `loops/notion-okr-pull.md`, every 15 minutes, **shipped `enabled: false`** per `loops/README.md`. Activation is free: Notion reads, cache writes, and #system notices.
- **Tests:** 15 in `tests/test_okr_pull.py` (parsing, every validation case, notices, the Notion read) and 5 more in `tests/test_notion_setup.py` (option drift, resume). The upsert, archive, and notice SQL was run against a scratch database built from 0033 through five cycles: retire and un-retire, delete and return, a daily re-notice, a fix clearing the flag, and an empty database.
- **Verified live 2026-10-28** (barry-agent, `PHASE-NOTION-N2.md`): the dry run found one KR with no Objective, which the operator fixed in Notion. The real run then cached 4 objectives and 16 KRs, a re-run left row ids unchanged, and the runtime check passed: a test initiative with no KR raised one #system notice, linking it cleared the problem, and deleting it set `archived_at`. Merged to `main` (`3028cad`) and enabled (`cd306b8`). Scheduled runs at 16:30 and 16:45 succeeded at $0. The operator set both relation limits by hand.

## N3 — Task Tinder updates

**Outcome:** S1.2 and S1.3.

**Schema** (migration):
- `okr_initiative_id BIGINT REFERENCES okr_initiatives(id)` on both `task_candidates` and `tasks`. Nullable, where NULL means Unassigned. On accept, the candidate's initiative copies to the task.
- `task_candidates.source_type` gains `operator` for `/todo` items.

**Discord:**
- **`/initiative item:<type-ahead> initiative:<type-ahead>`**. `item` suggests pending cards and open tasks, newest first, labelled with their title. `initiative` suggests active initiatives as "Initiative · KR". Running it again changes the initiative. Choosing "Unassigned" clears it. Operator-only. Type-ahead offers only initiatives that are Active in Notion. If an initiative is retired or paused in Notion, tasks keep their link and show the initiative with "(retired)" or "(paused)" until reassigned.
- **`/todo text:<…> initiative:<type-ahead, optional> due:<optional>`** writes a pending `task_candidates` row (`source_type='operator'`, confidence 1.0). It posts to #task-tinder like any card, because a to-do written today may not be a priority yet (N-D10). Accept, decline, and defer work unchanged.
- **Cards and checklist:** the Task Tinder embed gains an "Initiative" field. Each #tasks checklist line ends with `· <initiative>` or `· Unassigned`. Both redraw after `/initiative`.

**Notion To-Do database.** One row per task. Properties: Task (title), Initiative (relation), Key Result (rollup through Initiative), **Done** (checkbox, operator-owned), Due (date), Source (select: discovery / outreach / inbound / operator), Created (date), CoS id (number). *Superseded by N-S17 (2026-11-10):* Task, Due, Initiative, and Done are Notion-owned and never overwritten; Source, Created, and CoS id are CoS-written. ~~Title, **Initiative**, Source, and Due are overwritten from Postgres. Done is never overwritten. Initiative is display-only here: assignment happens in Discord (N-D11).~~ The database description says so. The Initiative relation is one-way (`single_property`), so the master Initiatives database gains no reverse property (see N4).

**Neutral titles (N-D9).** A task whose source names a prospect never sends its real title. `outreach_stale_signal` tasks push as "Outreach follow-up · open in NocoDB", and `inbound_lead` tasks as "Inbound lead follow-up · open in Discord". Each title is suffixed with the CoS id so rows stay distinguishable. The real text stays in Postgres and Discord. A pure test asserts that no title for those sources contains the source text.

**Flows:**
- **Accept** (any source, including `/todo` cards): the push creates the To-Do row. It runs immediately and is retried by the 5-minute loop if Notion is down.
- **Done ticked in Notion:** the pull sets `tasks.status='done'` and `completed_at`. If the task has a linked follow-up (`tasks.follow_up_id`), the pull also closes it. The #tasks checklist then refreshes.
- **Done unticked:** the task reopens.
- **Backfill:** a one-time `cli.notion_backfill_tasks` pushes the 16 tasks accepted before N3 as Unassigned.

**Verification:**
1. Pure tests: type-ahead choice builders, including the 25-choice cap and 100-character truncation. Candidate → task initiative copy. Done/undone transitions. Checklist line rendering.
2. Runtime smoke test: `/todo` with an initiative creates a To-Do row showing that initiative. `/initiative` on a pending card updates the card embed. Accepting it creates the To-Do row. Ticking Done closes `tasks` and the follow-up, and the checklist drops the line. The backfill shows 16 Unassigned rows, and running it again adds none.

**Build notes (2026-10-28):**
- **Migration 0034** (applied to `aiadaptive_cos`; `verify_schema.sql` updated): `okr_initiative_id` on `task_candidates` and `tasks`, `task_candidates.due_date`, and `notion_sync.synced_done`. `source_type = 'operator'` needs no DDL: the column has no CHECK.
- **Spec gap closed — `/todo due:` had nowhere to live.** Candidates had no due date, so 0034 adds one and accept copies it to `tasks.due_date`, as it does the initiative.
- **Spec correction — status vocabulary.** `tasks` uses `open` and `completed`, not `done`. `follow_ups` had no closed value, so it uses `completed` with `completed_at`.
- **Follow-ups move with their task from both surfaces.** `tasks_checklist.complete_task` and `reopen_task` now close and reopen the linked follow-up in the same statement. Before N3, the #tasks Done button left the follow-up open. The Notion path calls the same two functions.
- **Discord:** `agents/discord_bot/cogs/initiatives.py` adds `/initiative` and `/todo` (operator-only, type-aheads from `agents/_lib/initiatives.py`). The Task Tinder card gains Initiative and Due fields and redraws after `/initiative`. Each checklist line ends with its initiative or "Unassigned". A label reads "(paused)", "(done)", or "(retired)" when the initiative is paused, finished, or removed or malformed in Notion. The spec named "(retired)" and "(paused)"; Initiatives have no Retired status, so "(done)" covers Done.
- **Notion:** `cli.notion_setup` now also creates "To-Do" under the root page, beside "OKRs — Master", with a one-way Initiative relation and the Key Result rollup. The rollup is added in a second call; if Notion refuses it, setup prints it as a manual step. Its id is recorded as `todo_database`.
- **Deviation — one 5-minute job, no immediate push.** `agents/notion/todo_sync.py` (loop `notion-todo-sync`, **shipped `enabled: false`**) merges Done and pushes rows in one pass every 5 minutes, which meets both S1.3 times. The bot makes no Notion calls, so an accept reaches Notion on the next cycle rather than at once.
- **Deviation — no `cli.notion_backfill_tasks`.** The first sync run creates a row for every existing task, as Unassigned, and re-running creates none (`notion_sync`). A row deleted in Notion is recreated; a row added by hand in Notion is left alone.
- **Done merge (N-S16):** `todo_schema.merge_done` compares Postgres, Notion, and `synced_done`. With one boolean per side, the side that differs from the last agreed value is the side that changed. A side flipped and flipped back between two syncs counts as unchanged.
- **Tests:** 36 new or changed (`test_initiatives.py`, `test_todo_sync.py`, setup, checklist, Task Tinder, and cog), including the neutral-title guard. The SQL ran against a schema copy of `aiadaptive_cos`: `/todo`, refusal of a paused initiative, card label and redraw query, `/initiative` set and clear, accept copying initiative and due date, check-off and reopen moving the follow-up, the "(paused)" label, and sync create, skip, and a Notion tick completing the task and its follow-up.
- **Pending:** live setup of the To-Do database, the runtime smoke test, and the bot restart (barry-agent, `PHASE-NOTION-N3.md`). *(Done 2026-10-29.)*

**Build notes (2026-11-10), N-S17 — Notion owns To-Do content:**
- **Migration 0036:** `notion_sync.synced_fields` (JSONB), the title, due, initiative, and done values both sides last agreed on. Not yet applied.
- **`todo_schema.merge_field`** replaces `merge_done`. It applies one rule to each owned field: agree when both sides match; take Notion when Notion changed or there is no agreed value yet, which includes both sides changing; otherwise push Postgres's value.
  - Rows from before 0036 have no agreed values, so on the first sync any difference is taken from Notion. Done falls back to `synced_done`.
- **Writes are partial.** The sync PATCHes only the fields Discord won, plus Source, Created, and CoS id when they changed. `content_hash` now covers only those three, so the first cycle after deploy rewrites them once on every row.
- **Held values.** A Notion Initiative naming more than one page, or a page the OKR pull hasn't cached, is held: neither side changes, and it is retried each cycle. So is a blank title, because `tasks.title` is NOT NULL.
- **Neutral titles (N-D9).** A prospect-source task's title is never merged, so an edit to it in Notion stays in Notion only.
- **Imports.** A row with no CoS id and a title becomes a task with a follow-up: open, or completed if Done is ticked. Its initiative is mapped through `okr_initiatives`. The CoS writes Source "notion", Created, and CoS id back to the row. Blank rows wait until they have a title. A row whose CoS id matches no mapped task is left alone.
- **Unchanged:** a row deleted in Notion is recreated from Postgres. The dashboard databases stay CoS-written: they hold computed values.
- **Pending:** apply 0036, update the To-Do database description, the dry run, and the smoke test (barry-agent, `PHASE-NOTION-N4.md`, E5–E6).

## N4 — Dashboard

**Outcome:** S1.4. Layout: the draft `~/dashboard-preview/cos-dashboard-preview.html` (2026-10-05), with one structural change. The scorecard nests **Objective → Key Result → Initiatives**.

**Verify before build.** Check whether the API can create linked database views and chart views (see Risks). N2 didn't need views, so this wasn't checked there. If the API can't, the N4 setup prints a one-time manual checklist, as `cli.notion_setup` does for relation limits. Record the result in the N4 build notes.

**Notion side.**
- **Page "<quarter> Dashboard"**, for example "Q4 2026 Dashboard" (separate from the master document). It has header properties, 4 stat callouts, a "Needs your attention" callout, and linked database views. It shows only KRs whose Objective has the current Quarter and Status Active.
- **KR Scorecard database** (CoS-owned mirror): one row per active KR. Key Result (relation), Objective (rollup through Key Result), Initiatives (rollup through Key Result), Current, Target, Progress (bar), Status, Note, Updated.
- **Initiative Status database** (CoS-owned mirror): one row per active initiative. Initiative (relation), Key Result (rollup), Open to-dos, Done to-dos, Idle (checkbox: no open to-dos). The CoS can't write counts into the master Initiatives database, because the operator owns it (N-S1).
- **One-way relations only.** Every relation from a CoS-owned database into a master database is created as `single_property`, so Notion adds no reverse property to the operator's databases. The same rule applies to the N3 To-Do Initiative relation. The Key Result rollup on To-Do still works through it.
- **Weekly Snapshots database** (CoS-owned mirror): one row per week, one number property per charted KR. It feeds the trend charts. It mirrors `okr_snapshots`.
- **"Needs your attention": counts only** (operator, 2026-10-16). For example, "3 outreach touches unsent — open NocoDB". No company names. The link opens only on the tailnet.
- **Higgins Discord summary** (operator, 2026-10-16): 5 lines to #dashboard, covering north-star KRs, the worst KR, attention counts, and system health, plus the Notion link. The worst KR is the Off track KR with the lowest score (see Scoring), or the lowest At risk KR if none is Off track. This replaces the full text report in `80-telemetry-layer.md`. That doc gets updated in the N4 change.

**Metric registry.** `_lib/kr_metrics.py` declares a *kind* and a *window* for every metric id, so scoring never depends on a property the operator could set wrong. A **cumulative** metric counts events inside its window and grows over time. A **point** metric is a level or rate measured at push time.

| Metric id | Kind | Window | Source (`15-okrs-q4-2026.md` §1) |
|---|---|---|---|
| `engagements_signed` | cumulative | quarter to date | KR1 |
| `median_engagement_value` | point | engagements signed this quarter | KR2 |
| `project_to_maintenance_rate` | point | rolling 90 days | KR3 |
| `cold_sequences_live` | point | at push time | KR2.1 |
| `touches_on_schedule_rate` | point | touches whose window closed this quarter | KR2.2 |
| `sequences_completed` | cumulative | quarter to date | KR2.3 |
| `conversations_opened` | cumulative | quarter to date, from status transitions (gap M3) | KR2.4 |
| `calls_booked` | cumulative | quarter to date, from status transitions (gap M2, M3) | KR2.5 |
| `proposals_sent` | cumulative | quarter to date | KR2.6 |
| `followups_on_time_rate` | point | follow-ups whose deadline fell this quarter | KR4.1 |
| `agent_run_success_rate` | point | last 7 days | KR4.2 |
| `llm_spend_month` | cumulative | calendar month to date | KR4.3 |
| `manual` | point | the KR's Manual value | any |

A metric returns `no_data` when its window holds no rows to measure (for example, a median with no signed engagements, or a rate with an empty denominator).

**Scoring** (thresholds settled, N-S15). Statuses match the dashboard preview.

| Status | Rule |
|---|---|
| ⚪ No data | The metric returned `no_data`, or the KR is `manual` with a blank Manual value. |
| 🔧 Set target | Target is blank. Current still shows. |
| ⏳ Too early | A cumulative, Higher-is-better KR before day 15 of its window that would otherwise score At risk or Off track. Without this rule, every cumulative KR scores Off track in week 1. |
| 🟢 On track | Score ≥ 1.0. |
| 🟡 At risk | 0.9 ≤ score < 1.0 for a point KR. 0.7 ≤ score < 1.0 for a cumulative KR. |
| 🔴 Off track | Below At risk. |

The **score** compares Current to where it must be now:
- **Cumulative, Higher is better:** Current ÷ (Target × elapsed share of the window). The window is the quarter, or the month for `llm_spend_month`.
- **Cumulative, Lower is better:** (Target × elapsed share of the window) ÷ Current. On track when spend is at or under the prorated budget.
- **Point, Higher is better:** Current ÷ Target.
- **Point, Lower is better:** Target ÷ Current.
- **Lower is better with Current at 0:** On track, with no division.

**Progress** (the bar) is Current ÷ Target, capped at 100%, for Higher-is-better KRs. For Lower-is-better KRs, Progress stays blank, because a fuller bar would read as worse. Status carries the judgment.

**CoS side.**
- **Migration `okr_snapshots`:** `week_start DATE` (a Monday), `okr_key_result_id BIGINT NOT NULL REFERENCES okr_key_results(id)`, `metric TEXT`, `value NUMERIC` (NULL for `no_data`), `target NUMERIC`, `status TEXT`, `computed_at TIMESTAMPTZ`, and `UNIQUE (week_start, okr_key_result_id)`. Owned by `barry_agent`. It also stores `metric` because the operator can rebind a KR to another metric mid-quarter.
- **Monday 07:00 push:** compute every active KR through `kr_metrics`, upsert one `okr_snapshots` row per KR for the week that just ended, then push the scorecard, initiative status, and snapshot rows to Notion. A re-run in the same week overwrites that week's rows and changes nothing else.
- **Backfill:** a one-time `cli.notion_backfill_snapshots` computes `agent_run_success_rate` and `llm_spend_month` for each week from 2026-07-27. It attaches each row to the KR currently bound to that metric, with `target` and `status` NULL, because no target existed then. It needs the N2 OKR pull to have run.
- **Quarter rollover:** on the first push of a new quarter, the N4 setup creates that quarter's dashboard page. The previous page stays and stops updating. `okr_pull` accepts any Quarter value of the form `YYYY-Qn`, not only the options `cli.notion_setup` created.

**Verification:**
1. Pure tests: each metric against fixture rows, including the `no_data` path. Each status rule, including Too early on day 14 and day 15, Set target, both Lower-is-better formulas, and a blank Progress for Lower is better.
2. Parity: after a push, every Current matches `kr_metrics` output, and every row in `okr_snapshots` for that week matches the scorecard.
3. A second push with no data change makes 0 page updates.
4. Schema: after N4 setup, the master Key Results and Initiatives databases have no new properties.

**Build notes (2026-10-29):**
- **Verify before build — done.** Notion's views API (`POST /v1/views`, launched 2026-03-19, covered by the pinned `2026-03-11`) creates linked database blocks, table views with filters and sorts, and chart views (`chart_type: line`). Callouts update in place (`PATCH /v1/blocks/{id}`). So the setup creates every view, and no manual checklist is needed. Notion's changelog (2026-08-13) records a fixed bug where a view saved without its filter, so setup reads each view back and prints `WARN` if the filter is missing. The live setup run confirms the response shapes (`PHASE-NOTION-N4.md`).
- **Migration 0035** (`okr_snapshots`, as specified; `week_start` is checked to be a Monday). Applied to `aiadaptive_cos` 2026-10-29. `verify_schema.sql` expects 40 tables.
- **`agents/_lib/kr_metrics.py`:** the registry, windows, `compute`, and scoring as specified. Rates are percentages (0–100), matching the targets in Notion. Counts and sums never return no_data; a median or rate with an empty denominator does.
  - `touches_on_schedule_rate` leaves out a touch skipped before its window closed: a skip is a decision, not a miss.
  - `project_to_maintenance_rate` links each engagement to a later `maintenance_converted` through `client_id` (0030).
  - `calls_booked` adds `/outcome` calls only when they have no outreach target, so nothing counts twice (gap M2).
  - A quarter-window metric stops at its quarter's last day (`clamp`).
  - `llm_spend_month` at Monday 00:00 on the 1st reports the full previous month.
- **Which quarter a week belongs to:** the quarter its Monday falls in. So the week that spans a quarter's end closes that quarter, and the new quarter's page is built by the first push whose week starts in it (rollover).
- **Notion layout.** `cli.notion_setup` creates KR Scorecard, Initiative Status, and Weekly Snapshots under the root page, beside To-Do, then the current quarter's page (`agents/notion/dashboard_page.py`).
  - **Spec addition — every row carries a Quarter.** The page's tables filter on it, so a past quarter's page keeps its own rows after rollover.
  - **Deviation — the trend charts are unfiltered.** They span every week, so the backfilled July–September weeks show. The 4 charts are agent run success, LLM spend, engagements signed, and sequences completed. Weekly Snapshots has a column for each of the other computed metrics, to chart by hand.
  - **Spec gap — the 4 stat callouts were unnamed.** They are north star, pipeline, follow-through, and system health, following the preview.
  - **Not built from the preview:** the outreach funnel table and the data-gaps notes. The spec doesn't list them.
- **Attention counts** (N-S8): sourced companies awaiting review, touches unsent past their window, overdue follow-ups, Task Tinder cards awaiting a decision, and agents with a failed run in 7 days. Counts only.
- **Discord summary:** `agents/notion/dashboard_push.py`, no LLM call. It posts only on the week's first run: a re-run finds the snapshot rows already there and skips the post. `DASHBOARD_CHANNEL_ID` is in `agents/discord_bot/config.py` (set 2026-10-29); while it is 0 the push skips the post and says so. `80-telemetry-layer.md` marks the Higgins digest superseded.
- **Loop `notion-dashboard-push`:** Mondays 07:00, **shipped `enabled: false`**.
- **Backfill:** `cli.notion_backfill_snapshots`, as specified. It also writes the Weekly Snapshots rows, and it never overwrites a week that already has a row.
- **Tests:** 53 new. `test_kr_metrics.py` covers windows, no_data, and every status rule: Too early on days 14 and 15, Set target, both Lower-is-better formulas, and the blank Progress. `test_kr_metrics_db.py` runs every metric's SQL against fixture rows in temporary tables (set `KR_METRICS_TEST_DSN`; it skips otherwise). `test_dashboard.py` covers the page build, resume, and filter warning, the hash skip (verification 3), and the summary. The setup tests cover the new databases, and verification 4: no new property on the master databases. Every metric also ran read-only against `aiadaptive_cos`.
- **Pending:** live setup, backfill, first manual push, and the parity check (verification 2) (barry-agent, `PHASE-NOTION-N4.md`).

## N5 — Tartt review (top 10 per day)

**Outcome:** S1.5.

- **Content Review database:** the day's top 10 `content_items` by `interest_score` (operator, 2026-10-16). Properties: Title, URL, Source, Summary, Interest score, Collected, **Decision** (Keep / Dismiss / Research this), Decided, and **Used in** (relation to Articles, N6).
- **Pull:** a Decision writes `content_items.engaged_at` and `engagement_type`. "Research this" also writes one `task_candidates` row (`source_type='discovery'`), which reaches Task Tinder through the existing path.
- **Cull:** undecided pages older than 14 days are archived in Notion. Postgres is untouched.
- **No learning in v1:** decisions are recorded, but interest weights don't change until about 100 decisions exist.

**Verification:** pure tests for the decision mapping, top-10 selection, and cull dates. Runtime: a Keep reaches `engaged_at` within one cycle. Research this creates exactly one candidate, even across repeat polls.

## N6 — Writing workflow

**Outcome:** S1.6. This increment is **Notion setup plus written instructions**. The drafting loop runs in claude.ai or the desktop app through the Notion connector (operator, 2026-10-16), so no CoS code reads or writes drafts.

### Content structure (recommended)

A long-form newsletter piece is the **parent**. Short-form posts and video scripts cut from it are **derivatives**: separate pages linked back to their parent. One page per thing, and each page carries its own draft history.

| Database | One page per | Properties |
|---|---|---|
| **Articles** | Newsletter piece | Title, Status (Drafting / Ready / Published), Latest draft (number), Publish date, Published URL, Sources (relation → Content Review), Initiative (relation, optional — ties writing to an OKR initiative) |
| **Derivatives** | Short-form post, thread, or video script | Title, **Parent article** (relation, limit 1), Format (LinkedIn post / X thread / Short video script / Long video script), Status (Drafting / Ready / Published), Latest draft (number), Published URL |

**Why separate pages, not sections of the article page:** a derivative has its own status, draft history, and publish date. As a section it would share the article's single status, and you couldn't tell which LinkedIn post shipped. The relation keeps the family together. The article page shows its derivatives as a linked view.

### Page convention (both databases)

```
[Callout] Latest: Revision 3 · Status: Drafting · Updated 2026-10-16

▸ ## Revision 3 — 2026-10-16      ← toggle H2, newest first
    (draft body)
▸ ## Revision 2 — 2026-10-12
    (draft body)
▸ ## Revision 1 — 2026-10-09
    (draft body)

## Notes                          ← optional, plain H2 at the bottom
```

- The callout at the top is the human-readable "which draft is latest". The `Latest draft` and `Status` properties hold the same facts for database views.
- A new draft is a new toggle H2 inserted **above** the previous one, numbered previous + 1. Earlier revisions are never edited.

### Claude instructions

A Notion page "Writing with Claude — instructions", shared with the connector. It tells Claude to:

1. Read the article page, its Sources, and its derivatives before drafting.
2. To save a draft: insert `## Revision N+1 — <date>` as a toggle H2 above Revision N, put the full draft inside it, update the callout, and set `Latest draft` to N+1. Never edit an earlier revision.
3. Change Status only when the operator says so.
4. For a derivative: create it in Derivatives with Parent article set, using the same convention.

The operator adds the same text to a claude.ai Project's instructions, so every writing chat starts with it.

**Verification:** in claude.ai, ask Claude to draft a revision of a test article. The result has exactly one new toggle H2, numbered one higher. The callout and `Latest draft` match it. Earlier revisions are byte-identical before and after (compare with the page history).

---

## N7 — Daily plan

**Outcome:** S1.8. Added 2026-11-11 (rev 2.2). **Accepted 2026-11-11 (N-S18).**

**Why.** On 2026-11-11 the operator had Claude, in a separate claude.ai session, write a 4-week plan for Mon Nov 16 to Fri Dec 11, 2026 ("4-Week Plan: Nov 16 to Dec 13, 2026", a page under the root). The plan covers Social Media Phases 1–4 and the December Fifty. That session also set up a weekday 06:00 routine, which runs outside the CoS. The routine reviews the prior day, carries unchecked items forward to a new "To-Do: <date>" page, and lists today plus the previous four pages in a section it added to the Q4 dashboard. That gives the operator a second to-do list that #tasks, the To-Do database, and the dashboard's open to-do count don't see. It also gives the dashboard page a second writer that has no ledger and no tests. N7 moves the routine into the CoS and keeps the plan, which the operator authors.

**Scope.**
- **In:** a one-time import of a plan page into Postgres, a weekday loop that turns each day's plan items into CoS tasks and carries forward unfinished ones, a "Daily plan" section on the dashboard, and a Discord summary each morning.
- **Out:** writing plans. That stays with Claude through the operator's Notion connector. Also out: any LLM call, and any change to KRs. Plan tasks record work done, not outcomes. KRs keep counting from their own tables, so a ticked "Hold 2 calls" doesn't move Discovery calls booked.

### Plan page format (the import contract)

The importer reads the page format the 2026-11-11 plan uses, and future plans must follow it:

- **Window:** a paragraph line `Window: Mon Nov 16 to Sun Dec 13, 2026`. It sets the year for each day heading.
- **Day heading:** an H3 that starts with a date (`### Mon Nov 16 (240 min: …)`). An H3 that contains `OFF` has no items.
- **Day table:** the first table under each day heading. Its header row starts `Task | Min | Initiative`, and the last column is the context (`Context` or `Context and done-when`). The KR and Obj columns are ignored, because each initiative already belongs to exactly one KR (N-S4).
- **Standing block:** the table under the H2 that starts `Every weekday`. Its rows are added to every day that has a day heading and isn't OFF, ahead of that day's own rows.
- **Cut-first marker:** a task that starts with 🔻 sets `cut_first`. The importer strips the marker from the title.
- **Initiative names** match `okr_initiatives.name`, ignoring case. A cell may give a unique prefix ("December Fifty" for "December Fifty call sprint"). A name that matches no initiative, or more than one, fails the whole import and lists every bad cell. Only Active initiatives match.

### Schema (migration 0037)

- **`plans`:** `id`, `notion_page_id` (unique), `title`, `starts_on`, `ends_on`, `imported_at`, and `status` (`active` or `retired`). At most one plan is active, enforced by a partial unique index.
- **`plan_items`:**
  - Columns: `id`, `plan_id`, `day` (date), `position` (smallint), `title`, `minutes` (smallint), `okr_initiative_id`, `context`, `standing` (bool), `cut_first` (bool), and `task_id` (a nullable FK to `tasks`, unique).
  - `UNIQUE (plan_id, day, position)`.
  - `task_id` stays NULL until the loop creates that item's task.
- Both tables are owned by `barry_agent`. `tasks` doesn't change. `tasks.status` gains the value `skipped`, which needs no DDL because the column has no CHECK.

### Import: `cli.notion_plan_import <page-url> [--from YYYY-MM-DD] [--dry-run]`

- Reads the page through the REST client: table blocks, then their `table_row` children.
- Writes one `plans` row and one `plan_items` row per task per day, then marks any earlier active plan `retired`.
- **`--dry-run`** prints each day's item count and total minutes and writes nothing. The totals must match the page's day headings and "The honest math" table. For the 2026-11-11 plan that's 19 days and 4,570 minutes.
- **Re-import** of the same page replaces only items whose `task_id` is NULL. Items that already have tasks are left alone. To change today's or earlier work, the operator edits the To-Do row (N-S17).
- **`--from`** skips days before that date. Use it when the cutover falls after the plan's first day.

### Loop `notion-plan-daily` (Mon–Fri 06:00, `agents/notion/plan_daily.py`)

1. **Find the day.** "Today" is the current date. The "prior working day" is the latest plan day before today, so Monday reviews Friday and the day after Thanksgiving reviews Wednesday. If today has no plan items (a weekend, an OFF day, or no active plan), the loop writes its `agent_runs` row and stops.
2. **Carry forward.** Each open task linked to a plan item and due before today:
   - **Standing item:** closes as `skipped`, and so does its follow-up, because today's instance replaces it (N-D14).
   - **Any other item:** `due_date` moves to today. The To-Do sync pushes the new Due, unless the operator changed Due in Notion. A row the operator moved to a later date is no longer due before today, so the loop doesn't touch it.
3. **Create today's tasks.** For each of today's items with no task, `task_tinder.create_plan_task(...)` creates a follow-up and a task in one transaction:
   - The task gets the title, `due_date` = today, the initiative, `description` = context, and the link back through `plan_items.task_id`.
   - The follow-up's `deadline` stays NULL, so plan tasks don't count toward the Follow-ups closed on time KR (N-D15).
   - `task_tinder` stays the only writer of `tasks` (the separation guard test).
4. **Update the dashboard view.** Set the "Daily plan" view's Due filter to the prior four plan days through today (see Dashboard).
5. **Post the summary** to #tasks (N-D16). It has three lines and no LLM:
   - `Fri Nov 20: 5 of 7 done · 165 of 255 min · 2 carried to today`
   - `Today, Mon Nov 23: 9 tasks · 285 min (budget 180) · 3 marked 🔻`
   - a link to the dashboard page.
6. **Record the run** in `agent_runs` (`agent_name='notion-sync'`, `function_label='plan_daily'`, `usd_cost=0`).

The next To-Do sync, within 5 minutes, pushes the new tasks and Due changes to Notion. The loop makes no Notion row writes of its own.

### To-Do database changes

- **New CoS-written properties:**
  - **Minutes** (number).
  - **Planned for** (date): the plan item's original day. A row whose Due is later than Planned for has been carried forward.
  - **Context** (text, cut to 2,000 characters).
  - Like Source, Created, and CoS id, these are written from Postgres and never pulled. `cli.notion_setup` adds them.
- **Source** gains the option `plan`, set for any task linked to a plan item.
- **`skipped` tasks:** the sync pushes them with Done unticked, so a skipped standing item stays visible on its own day. Ticking one in Notion completes it: `complete_task` accepts `open` or `skipped`.
- Rows for future days don't exist until their morning, so the To-Do database, the #tasks checklist, and the dashboard's open to-do count show only today and earlier.

### Dashboard

- **Daily plan section:** `ensure_page` adds a "📋 Daily plan" heading and a linked table view of the To-Do data source, placed after the attention callout and before the KR Scorecard.
  - Filter: Source = plan, and Due within the window that step 4 sets.
  - Grouped by Due, newest first. Columns: Task, Done, Minutes, Initiative, and Planned for.
  - The heading and the view are recorded in `notion_sync` like the other dashboard blocks, so a re-run finds them.
- **`notion_client.update_view`** (`PATCH /v1/views/{id}`) is new.
- The weekly dashboard push doesn't change.

### Cutover from the external routine

1. **Operator:** turn off the claude.ai routine before the first CoS run.
2. **barry-admin:** delete the routine's "📋 Daily To-Dos" section from the dashboard: one heading, one paragraph, and the list items. The CoS never tracked these blocks. Keep the Daily To-Dos pages as history, or archive them.
3. **barry-agent:** import the plan with `--from <first CoS day>`, then let the loop run.
   - If cutover happens after Mon Nov 16, any items still open on the routine's latest page don't carry across.
   - The operator adds each one as a row in the To-Do database, and the sync imports it (N-S17).
4. **Target:** before Mon Nov 16 06:00. **Fallback:** Mon Nov 23, with the routine still running during week 1 under the guardrails in the Risks table.

### Verification

1. **Pure tests:**
   - Page parsing on a fixture that copies the 2026-11-11 plan's block structure: 19 days, 4,570 minutes, the standing block added to each day, OFF skipped, 🔻 stripped, and prefix matching (unique, none, and ambiguous).
   - Day selection across a weekend and an OFF day.
   - Carry-forward rules: standing items skipped, other items moved, and a later Due left alone.
   - The summary's lines, including singular and plural forms and the budget line.
2. **DB tests** (temp tables, as in `test_kr_metrics_db.py`):
   - Import, then re-import without duplicates.
   - Creating tasks twice in one day creates each task once.
   - Plan follow-ups have a NULL `deadline`, and `followups_on_time_rate` doesn't change.
3. **Runtime** (barry-agent):
   - The import dry run shows 4,570 minutes.
   - The first run creates the day's tasks, which appear in Notion and #tasks within 5 minutes.
   - The next morning:
     - An unticked task is carried forward with Due = today and Planned for = yesterday.
     - An unticked standing item is skipped.
     - The dashboard view shows both days.
     - #tasks has the summary.

**Build notes (2026-11-11):**
- **Migration 0037** (`plans`, `plan_items`, owned by `barry_agent`; `verify_schema.sql` expects 42 tables). Applied 2026-11-11. `tasks.status` and `follow_ups.status` take `skipped` without DDL.
- **Import:** `agents/notion/plan_import.py` (pure `parse`, plus `read_blocks` and `save`) and `cli.notion_plan_import`. Two checks beyond the spec:
  - a day heading's minutes, as in `(240 min`, must equal its rows' sum;
  - a heading's weekday must match its date.
  The importer fails with every problem listed. A day with a bad row skips the minutes check, so one mistake isn't reported twice.
- **Loop:** `agents/notion/plan_daily.py`, loop `notion-plan-daily` (Mon–Fri 06:00, **shipped `enabled: false`**). It posts only on the run that created today's tasks, so a re-run doesn't post twice. `--date` runs it as of another day, for testing.
- **Tasks:** `task_tinder.create_plan_task` creates the follow-up and task and sets `plan_items.task_id` in one transaction. It locks the item, so a second run creates nothing. `tasks.description` holds the context. `tasks_checklist.complete_task` now also completes a `skipped` task.
- **To-Do:** the sync reads `skipped` tasks too (shown as not Done) and joins `plan_items`. Plan tasks get Source `plan` and the Minutes, Planned for, and Context columns. Other tasks' facts and hashes are unchanged, so deploying rewrites no existing row. `cli.notion_plan_setup` adds the three columns and the `plan` option to the existing To-Do database, then adds the dashboard section. Until it runs, `cli.notion_setup` reports those columns as drift.
- **Dashboard:** the heading goes after the attention callout through `append_blocks(…, after=)`, which uses the 2026-03-11 `position` object. The view is created after the heading, and later runs change only its filter through `notion_client.update_view`. Both ids are recorded as `dashboard_block` rows `<quarter>:plan:heading` and `<quarter>:plan:view`, which the Monday push ignores.
- **Tests:** 31 new.
  - `test_plan_import.py` has a fixture that copies the 2026-11-11 page's structure. It checks 19 days, 145 tasks, 4,570 min, and 7 🔻 rows totaling 355 min, all matching the page.
  - `test_plan_daily.py` covers the pure parts. With `PLAN_TEST_DSN` set, it also runs import, two plan days, re-runs, a Saturday, a Due moved in Notion, and re-import on temp tables.
  - The loop's and sync's SQL, the import, task creation, and carry-forward also ran on a schema copy of `aiadaptive_cos` with 0037 applied.
- **Verified live 2026-11-11** (barry-agent, `PHASE-NOTION-N7.md` E1–E2): the positioned insert placed the heading under the attention callout, `PATCH /v1/views/{id}` changed the filter, and the import matched the page (19 days, 145 tasks, 4,570 min).

---

## N8 — Outreach leads in Notion, and a wider intake

**Outcome:** S1.9. Added 2026-11-12 (rev 2.3). **Accepted 2026-11-12 with the recommended defaults (N-S19). Built 2026-11-12; see the build notes.**

**Why.** The operator works from Notion, but every outreach contact is visible only in Discord. NocoDB, the intended work surface (`35-outreach-crm.md` §9), isn't running. Starting a sequence needs a Discord click (Gate 1, "Work this"). The operator wants outreach targets, with their company background and current message, in the Leads database, and wants to start a sequence by scheduling it there, so the whole loop runs on the Mac Mini.

Too few prospects reach the daily outreach list (operator, 2026-11-12). On 2026-11-12, 188 of 206 unreviewed discoveries had no proposed scores and so never reached Gate 0, and 20 accepted targets were stuck as candidates with no stage. Funding stage is also a hard requirement, which fits startups, not the operator's ICP of services firms with 10–250 staff. N8 therefore also removes funding stage as a criterion and widens Gate 0 (requirements R1–R5).

**This reverses containment (S1.7, S2, N-S11) for outreach targets (operator, 2026-11-12).** A copy of each target's company and contact details, and its current templated message, is stored in Notion. Postgres stays the system of record. Evidence, sent message bodies, replies, and transcripts stay in Postgres.

**Scope.**
- **In:**
  - One Leads row per `outreach_targets` row (44 on 2026-11-12), every status.
  - A daily push of company, contact, stage, last contact date, and current message.
  - A daily pull of Status, Start on, Stage, and Function state.
  - Sequence start from Start on, with a task on that day's list.
  - Real titles for outreach and inbound to-dos.
  - Funding stage removed as a requirement, S2 redefined as size fit, and Gate 0 opened to verified rows without proposed scores (R1–R5).
- **Out:**
  - Inbound `prospects` without a target row. Roy Kent already creates a target for leads scoring 0.7 or higher.
  - The 264 `outreach_discoveries`. Gate 0 stays in Discord.
  - A separate Companies database. Each target has one contact, so company fields are columns on the lead.
  - Setup code. barry-admin adds the columns once through the Notion connector, and the sync checks they exist.
  - Deleting rows. Nothing in Postgres or Notion is deleted except under a specific GDPR erasure request, which the operator handles by hand.

### Leads columns

Existing columns keep their meaning. Docent rows are unchanged, and the Docent plugin ignores rows whose Channel isn't Docent.

| Column | Type | Written by | Value for an outreach row |
|---|---|---|---|
| Name | title | CoS | Contact name, or the company name if there's no contact |
| Channel | select | CoS | `Outreach` (new option) |
| Email, Role | existing | CoS | `contact_email`, `contact_role` |
| Company | text (new) | CoS | `company_name` |
| Website | url (new) | CoS | `company_url`, or `https://` + `company_domain` |
| LinkedIn | url (new) | CoS | `contact_linkedin_url` |
| Background | text (new) | CoS | One line from the firmographic columns (migration 0024): sector, headcount, HQ, ownership, funding total and last round, founded year |
| Stage | select (new) | **Operator** while `candidate`, then CoS | `seed`, `series_a`, `series_b_plus`, `mature`, or empty. Optional and informational (R1). |
| Function state | select (new) | **Operator** while `candidate`, then CoS | `self_covered`, `under_led`, `vacant_seat` |
| Ready to start | checkbox (new) | CoS | Function state set and capacity free (R1) |
| Start on | date (new) | **Operator** | The day the sequence should start |
| Status | status | **Operator** for the after-contact values, CoS otherwise | See the status map |
| Last contacted | date (new) | CoS | Latest `outreach_touches.sent_at` |
| Next touch | date (new) | CoS | `due_date` of the first unsent, unskipped touch |
| Message | text (new) | CoS | Subject and body of that touch's latest packet. Long bodies are split into 2,000-character segments. |
| Message ready | checkbox (new) | CoS | The packet's `ready` |
| CoS id | number (new) | CoS | `outreach_targets.id` |
| Notes, Next step | existing | Operator | Never written by the CoS |

### Getting more prospects onto the list (R1–R5)

The gates before this change, for reference. A prospect reaches the daily list only by passing all four:

1. **Sourcing:** `outreach-discover` (daily 05:00: news queries and Apollo, 10–250 staff) or `outreach-sourcing` (the research agent, disabled since 2026-10-07; the only source of proposed scores).
2. **Gate 0:** unreviewed, verified (two kinds, or evidence from two domains), no failed checks, and proposed stage, function state, and S2–S5. Up to 25 a day, by ICP fit.
3. **Approval and start:** stage and function state set, capacity free.
4. **Daily list:** a touch whose window is open and isn't sent, skipped, or snoozed.

**R1. Funding stage is not a criterion (operator, 2026-11-12).**
- Migration 0038 replaces `outreach_targets_seq_ck` so `in_sequence` requires only `function_state` and `sequence_started_at`. `stage` stays as an optional, informational column, and its value CHECK stays.
- `outreach_intake.work_blocks` checks only `function_state`.
- `outreach_discovery.REQUIRED_PROPOSALS` drops `stage`.
- The research agent's dossier schema makes `stage` optional, and its prompt stops asking it to infer a funding stage for firms with no funding history.

**R2. Slot 1 doesn't depend on stage.** `selector.select` uses a new `any` rule set for slot 1 when `stage` is NULL, and `config/outreach/selector.yaml` defines it:
- an open req (`open_role_age_min: 1`) → `template-03-problem-specific-open`;
- otherwise → `template-07-value-first-noask`.

Both are already slot-1 templates in the Seed rules and neither rule needs a funding trigger. Targets that have a stage keep their current rules. `arithmetic.yaml`'s `visible_vacancy_days` is unchanged. The operator reviews both templates' copy for startup framing before deploy (N-D21).

**R3. S2 measures size fit, not stage fit.**
- S2 is computed, not proposed: from `outreach_targets.headcount`, or from the discovery's `headcount_band` through `icp.parse_headcount`.
- Points (N-D22): 10–100 staff = 5, 101–250 = 3, unknown = 3, 1–9 or over 250 = 1. This follows `icp._HEADCOUNT_BANDS`, where unknown scores mid.
- The column keeps its name, `s2_stage_fit`, so `v_outreach_scored`, `rescore.py`, and the CHECK don't change. Migration 0038 updates its COMMENT to say it holds size fit. Migration 0038 also recomputes S2 for existing targets in SQL from `headcount` (19 of 44 have one on 2026-11-12; the rest score 3 as unknown).
- The 25-point score and the work (≥20) and watch (≥14) labels keep their thresholds.

**R4. Gate 0 shows verified rows without proposed scores.**
- `_eligible` drops `proposed_scores IS NOT NULL`. The verification bar and the failed-checks rule stay.
- Approving a row with complete proposals works as now: one click accepts, promotes, and starts the sequence.
- Approving a row without them accepts and promotes it as a `candidate` with S2 computed, and doesn't start it. It appears in Leads the next morning. The operator sets Function state (and S3–S5 if they want a score) and Start on there.
- On 2026-11-12 this raises today's eligible rows from 15 to 22. The larger gain needs R5.

**R5. Verification and scores for the rest of the pool.** 181 unreviewed rows don't meet the verification bar, including all 106 news-query rows. The research agent verifies stuck rows before researching new firms, but it ships disabled until its V6 probe passes. N8 runs V6, a `--dry-run` reviewed by the operator for accuracy and cost per candidate, and enables `outreach-sourcing` if the operator accepts it (N-D20). It stays within the $20/day outreach ceiling.

**The 20 stuck targets.** After R1 each needs only a Function state, which the operator sets in Leads.

### Status map

| Postgres `status` | Notion Status | Who sets it in Notion |
|---|---|---|
| `candidate` | New | CoS only |
| `in_sequence` | Contacted | CoS only (Start on starts a sequence) |
| `conversation` | Replied (new option) | Operator or CoS |
| `call_booked` | Call booked | Operator or CoS |
| `engaged` | Client | Operator or CoS |
| `dropped` | Not a fit | Operator or CoS |
| `opted_out` (new value) | Opted out (new option) | Operator or CoS |
| `watchlist`, `lost_to_hire`, `archived` | Parked (new option) | CoS only |

- **`opted_out` needs no DDL.** `outreach_targets.status` has no value CHECK.
- **Marking, not deleting.** Not a fit and Opted out change the status and keep the row on both sides.
- **Leaving a sequence.** When the operator sets an `in_sequence` target to Replied, Not a fit, or Opted out, the pull marks its unsent touches skipped (`skip_reason = 'notion_<status>'`), so `outreach-daily` builds no more packets for it.

### Loops

The morning order matters, because `outreach-daily` (05:45) builds packets only for `in_sequence` targets, and `outreach-gmail-draft` (06:00) drafts them. One module, `agents/notion/leads_sync.py`, has two entry points, because the loader allows one command per manifest:

1. **`notion-leads-pull`, daily 05:30.**
   1. Checks that the Leads columns exist. A missing column fails the run and posts to #system.
   2. Pulls Status, Start on, Stage, and Function state for every row with a CoS id. Each field merges against `notion_sync.synced_fields`, as in N-S17: a Notion change is applied, and when both sides changed, Notion wins. A Status the operator can't set (New, Contacted, Parked) is rejected and reported, and the next push restores it. Stage and Function state are taken only while the target is `candidate`.
   3. Starts each sequence whose Start on is today or earlier and whose target is `candidate`. It calls `outreach_intake.decide(id, "work")`, which runs the readiness and capacity checks, sets `in_sequence`, and creates the five touches in one transaction. A target that isn't ready stays `candidate` and is reported with its reason.
   4. For each touch whose window is open and that has no task yet (N-D17), `task_tinder.create_outreach_task(...)` creates a task and follow-up in one transaction: title `Outreach: <company>, send touch <n>`, Due = that touch's `due_date` (or today, if later), Source `outreach`. It goes through a `task_candidates` row with `source_type = 'outreach_touch'` and `source_ref = 'touch:<id>'`, created already accepted, so the To-Do sync's Source mapping and the separation guard still hold.
   5. `outreach_events` records each change with the old and new values, under the runtime role (its trigger uses `session_user`).
2. **`outreach-daily` (05:45) and `outreach-gmail-draft` (06:00)** run unchanged, now including the new sequences.
3. **`notion-leads-push`, daily 06:20.** Creates or updates one Leads row per target, hash-skipping unchanged rows (`notion_sync.entity_table = 'outreach_targets'`). It writes only CoS-written columns, so Notes and Next step are never touched.
4. **#tasks:** the pull posts one short message when something needs the operator: sequences started, starts refused, Leads values refused, or Gmail drafts to delete. *(Build change: the spec had `notion-plan-daily` add this line, but that loop posts only on plan days, and the pull holds the details.)*

Both new loops write an `agent_runs` row (`agent_name='notion-sync'`, `usd_cost=0`).

### To-Do changes

- **Real titles for outreach and inbound to-dos.** `NEUTRAL_TITLES` is removed, which reverses N-D9 and N-S11. The first sync after deploy rewrites those rows' titles, and from then on their titles merge under N-S17 like any other.
- **Source:** `outreach_touch` maps to the existing `outreach` option.

### Schema (migration 0038)

- `outreach_targets.start_on DATE`: the pulled Start on. Kept as a column, not in `synced_fields`, so the pull's start step is one indexed query.
- `outreach_targets_seq_ck` replaced: `in_sequence` requires `function_state` and `sequence_started_at`, not `stage` (R1).
- `COMMENT ON COLUMN outreach_targets.s2_stage_fit`: size fit from headcount, and a one-time recompute of existing rows (R3).
- No other DDL. `notion_sync` already maps any table.

### Verification

1. **Pure tests:** row properties for a full target, a target with no contact, and a body over 2,000 characters; the status map both ways, including a rejected Status; the Background line with missing fields; the merge with Notion-only, CoS-only, and both changed.
2. **DB tests** (temp tables, as in N7):
   - A Start on of today starts the sequence once, creates five touches and one task, and a second run does nothing.
   - A target with no `function_state` stays `candidate` and is reported.
   - Opted out on an `in_sequence` target skips its unsent touches and keeps the row.
   - The separation guard still passes.
   - A target with `function_state` and no `stage` can enter `in_sequence`, and its slot-1 touch resolves to T03 or T07 (R1, R2).
   - Approving a verified discovery with no proposed scores creates a `candidate` with S2 computed, and starts nothing (R4).
   - S2 for 50 staff, 180 staff, unknown, and 400 staff is 5, 3, 3, and 1 (R3).
3. **Runtime** (barry-agent):
   - The first push creates 44 Leads rows. A Docent row's `last_edited_time` doesn't change.
   - Setting Stage, Function state, and Start on = tomorrow for one candidate: the next morning it's Contacted, the task is in To-Do and #tasks, the Gmail draft exists, and Message is filled.
   - Setting Opted out on another row: the next morning Postgres has `opted_out`, and the row is still in Leads.
   - After deploy, Gate 0 shows the 22 eligible rows, and one of the 20 stuck targets starts after only Function state and Start on are set.
   - The V6 dry run's report is posted for the operator (R5).

**Build notes (2026-11-12):**
- **Migration 0038** (`outreach_targets.start_on` and its index, `outreach_targets_seq_ck` without `stage`, S2 recompute, column comments; `verify_schema.sql` checks it). Applied 2026-11-12 (S2: 35 targets at 5, 6 at 3, 3 at 1).
- **Migration 0039** re-creates `v_outreach_scored` with `start_on` appended. A view's column list is frozen at creation, so after 0038 the verifier's view-drift check failed. Applied 2026-11-12; `verify_schema.sql` shows no FAIL.
- **Leads columns and options** added 2026-11-12 by barry-admin through the Notion connector. Existing options kept their ids.
- **R1–R4:**
  - `outreach_intake.work_blocks` checks only `function_state`.
  - `selector.select` uses slot 1's `any` rule set when `stage` is NULL, and `selector.yaml` defines it (T03 with an open req, T07 otherwise).
  - `outreach_discovery`: `REQUIRED_PROPOSALS` is Function state and S3–S5; `approval_blocks` checks capacity only for a row that would start; `approve` copies whatever proposals exist and, without a complete set, returns `started: False` with a pointer to Leads; `promote` sets S2 from the discovery's `headcount_band` (`outreach.size_fit_from_band`).
  - The research agent's dossier makes `stage` nullable, and its prompt says not to infer a funding stage.
  - Gate 0 also excludes any discovery whose domain is already a target, in any status, so an opted-out firm isn't offered again. This settles the verify-before-build risk.
- **Re-anchoring (build addition).** Every candidate on 2026-11-12 had a trigger from Aug 21 to Sep 1, so a Start on in November would have opened with slots 1–4 already closed. The pull re-anchors `trigger_date` on the start day when slot 1's window has closed, the rule migration 0023 set for Gate 0 approvals. The original trigger kind and source URL stay.
- **2026-11-17 changes (operator):** Leads' Company column is renamed **Organization**, and Name holds the person only ("(no contact yet)" when none is known), so a row never shows the firm as the lead's name. **R5 done:** the operator judged the V6 probe accurate and `outreach-sourcing` is enabled. `checks.proposal_failures` no longer fails a dossier whose proposals are all empty, the V6 ExperiencePoint case. Gate 0 shows such rows, and approval adds a candidate (R4). A partial or invalid set still fails.
- **Leads:** `agents/notion/leads_schema.py` (pure) and `agents/notion/leads_sync.py` (`pull`, `push`, `--dry-run`, `--date`). `DATABASE_ID` is the Leads database id; the sync fails before writing anything if a column or option in `leads_schema.COLUMNS` and `OPTIONS` is missing.
- **Tasks:** `task_tinder.create_outreach_task` locks the touch, so a re-run creates nothing. The first pull after deploy also creates tasks for the open touches of the 11 sequences already running.
- **To-Do:** `NEUTRAL_TITLES` removed. A row that still shows a neutral title has no agreed title, so its first sync pushes the real title rather than pulling the neutral phrase into Postgres (`todo_schema.replaces_neutral_title`).
- **Gmail drafts:** `agents/outreach/gmail.py` can't delete a draft, so an ended sequence with an unsent draft is named in the #tasks message.
- **Audit:** the `outreach_events` trigger records `session_user`, not an application actor, so pulled changes appear under the runtime role with their old and new values.
- **Loops:** `notion-leads-pull` (05:30 daily) and `notion-leads-push` (06:20 daily), both shipped `enabled: false`. **Enabled and merged to `main` 2026-11-12** on the operator's go-ahead; the operator approved the T03 and T07 copy (N-D21) the same day. The first runs are the morning after barry-agent pulls `main`.
- **Tests:** 1,323 pass, plus `test_leads_sync.py`'s DB test with `PLAN_TEST_DSN`. Updated tests pin the new rules: no stage needed, stage-free slot 1, Gate 0 showing unscored rows, approval without proposals, size fit, and real To-Do titles.
- **Run on a copy of `aiadaptive_cos` with 0038 applied** (dropped afterwards):
  - A stage-free candidate with Function state and Start on started on T07, and its trigger moved from Aug 25 to the start day. Its five touches run Nov 16 to Jan 30.
  - A candidate without Function state was reported and left as a candidate.
  - Touch tasks: 12 created, 0 on re-run.
  - Opted out on a live sequence skipped its 5 unsent touches and named its Gmail draft.
  - All 44 targets planned as Leads rows; 10 carry a message.

---

## N9 — Off Discord: decisions, inputs, and notices in Notion

**Outcome:** S1.10. Added 2026-11-12 (rev 2.4). **Accepted 2026-11-12 with the revision (cards in To-Do, daily syncs) and the recommended defaults (N-S20). Built 2026-11-12; see the build notes.**

**Why.** The operator wants every required step on Notion, not Discord (2026-11-12). After N8, Discord still carries five decisions, four inputs, and three kinds of notice. On 2026-11-12, 212 Task Tinder cards were pending (177 discovery, 34 stale-signal, 1 operator), about 22 firms were eligible at Gate 0, and the briefing, #tasks summaries, and #system alerts were all Discord-only.

**The inventory, and where each item goes:**

| Discord process | Kind | N9 |
|---|---|---|
| `/todo`, `/initiative`, #tasks Done | input | Already in Notion To-Do (N3, N-S17). No change. |
| Gate 1 Work this, Drop | decision | Already in Leads: Start on, and Status = Not a fit (N8). |
| #outreach Contact button | notice | Dropped: it recorded intent only. N8's touch tasks hold the list. |
| Task Tinder (#task-tinder) | decision | **To-Do**, a Decision select on card rows (I1) |
| Gate 0 review (#outreach sheet) | decision | **Leads**, Channel = Discovery (I2) |
| Re-score stale signals (S4/S5 modal) | decision | **Leads**, S4 and S5 columns (I3) |
| Gate 1 Watchlist | decision | **Leads**, Status = Parked becomes settable (I3) |
| Outreach Defer (snooze a touch) | decision | **To-Do**, move the touch task's Due (I4) |
| `/outcome` | input | **Outcomes** database (I5) |
| #capture | input | **Capture** database (I5) |
| Tartt control (feeds and interests in #briefing) | input | **Sources** database (I5) |
| `/recall` | input | Not moved: Claude with the CoS's read-only tools answers instantly; a polled Notion row can't (N-D26) |
| #briefing, #tasks summaries | notice | **Briefings** database, one page per day (I6) |
| #system alerts | notice | Dashboard System callout, plus a comment that @-mentions the operator for urgent ones (I6) |
| #approvals (B2) | gate | **Stays in Discord** (N-D23) |

**Scope.**
- **In:** I1–I7 below.
- **Out:**
  - #approvals. It is the B2 gate on anything addressed to a third party. Its security rests on Discord: an operator-ID allowlist, typed confirmation, and 2FA (`PRD-b2-approval-gate.md` A1). S2 says Notion decides nothing gated. On 2026-11-12 its only item was the `noop_echo` test.
  - `/recall`.
  - Deleting the Discord cogs. N9 stops their posting (I7); removing the code is later cleanup.
  - Any LLM call. N9 adds none and removes one: Tartt control's Haiku intent parse.

### The common pattern

Every surface works like To-Do (N3) and Leads (N8): the CoS writes rows, the operator sets a few columns, and a poll reads them back.

- **Mapping:** `notion_sync` rows keyed by `(entity_table, entity_id)`. No new tables.
- **Merge:** operator-owned fields merge against `notion_sync.synced_fields`, and a Notion change wins (N-S17). Every other column is CoS-written and hash-skipped.
- **Idempotent writes:** every decision goes through the existing guarded function (`task_tinder.decide`, `outreach_discovery.approve` and `decide`, `outreach_rescore.apply_rescore`, `outreach_daily_surface.defer`), each of which updates only a row still in its undecided state. A decision made in both Discord and Notion during cutover takes effect once.
- **Operator check (N-D24):** a pulled decision is taken only if the page's `last_edited_by` is the operator's Notion user. barry-admin records that id once as `notion_sync` row `('notion_schema', 'operator_user')`. Any other editor's change is refused and reported, and the next push restores the row.
- **Schema check:** each sync checks its database's columns and options before writing, as `leads_schema.schema_problems` does, and fails with the list.
- **Setup:** barry-admin creates the new databases and columns once through the Notion connector, as for Leads, and records each database id in `notion_sync` (`'notion_schema'`, `'<name>_database'`). No setup CLI.

### I1. Task Tinder decisions in To-Do

Task Tinder cards become rows in the existing **To-Do** database, with a **Decision** select (operator, 2026-11-12). No new database.

**Which candidates:** every `task_candidates` row with `status IN ('pending', 'deferred')` and `confidence >= task_tinder.MIN_CONFIDENCE`, excluding `outreach_stale_signal` (I3) and `outreach_touch` (N8, created already accepted).

**New To-Do columns:**

| Column | Type | Written by |
|---|---|---|
| Decision | select: Accept, Decline, Defer | Operator |
| Defer until | date | Operator (blank means today + 7, `task_tinder.DEFER_DAYS`) |
| Evidence | text | CoS (`evidence_text`, cut to 2,000 characters) |
| Confidence | number | CoS |
| Card id | number | CoS (`task_candidates.id`) |

A candidate row also uses the existing columns:
- **Task:** `proposed_action`. You can edit it, and the edit becomes the task's title.
- **Source:** discovery, inbound, operator, and so on, as today.
- **Created.**
- **Due and Initiative:** you can set these before deciding.
- **Done:** ignored until the row is accepted.
- **CoS id:** empty until Accept.

**Telling cards from tasks.** A row with a Card id and no CoS id is a card.
- The To-Do sync's import of hand-added rows (N-S17) skips any row with a Card id, so a card never becomes a task by accident.
- barry-admin adds a **To triage** view (Card id is not empty, CoS id is empty, sorted by Confidence) and filters the existing task views to CoS id is not empty.
- The dashboard's open to-do counts and the #tasks checklist read Postgres `tasks`, so cards never count as tasks.

**The daily pull** (`notion-inputs-sync`, 05:15):
- **Accept:**
  1. Takes the row's Task, Due, and Initiative into the candidate.
  2. Calls `task_tinder.decide(id, "accept")` and `promote`, the path the Discord Accept button uses.
  3. Re-keys the **same row** to the new task: writes its CoS id and records the `notion_sync` `tasks` mapping with the agreed fields, so the 5-minute To-Do sync treats it as an existing task and doesn't create a second row.
  4. Clears Decision.
- **Decline:** `decide(id, "decline")`. The row is archived.
- **Defer:** `decide(id, "defer")` with the row's Defer until. The row stays, with Decision = Defer. **New (N-D29):** when that date passes, the pull sets the candidate back to `pending` and clears Decision, so the card comes back. Today a deferred card never re-surfaces (`task_tinder.py` notes it as a future enhancement).

**The daily push:** writes a card row for each new candidate. Card rows' CoS-written columns are hash-skipped like any other row.

**Backlog:** the first push adds about 178 card rows (177 discovery, 1 operator). They appear only in the To triage view.

### I2. Gate 0 in Leads

Each morning, the Leads pull also writes the Gate 0 daily window, `outreach_discovery.list_for_review()` (up to 25, with its exploration buckets), as Leads rows with **Channel = Discovery**, mapped as `notion_sync` `('outreach_discoveries', id)`.

- **CoS-written columns:** the N8 company and contact columns, plus:
  - **ICP fit** (number).
  - **Verification** (text): `verification_note` and the verification kinds.
  - **Background**: the description and pain hook.
  - **Proposed** (text): the agent's proposed scores and reasons, when present.
- **Operator columns:**
  - **Review:** Approve, Reject, or Defer.
  - **Reject reason:** a select of the 9 `REJECT_REASONS`.
  - **Name, Email, Role:** editable on Discovery rows only. The existing "Edit contact" button becomes these edits, pulled through `outreach_discovery.update_contact`.
- **Approve:** `outreach_discovery.approve(id)`. When it promotes the firm, the CoS re-keys the same Notion page from the discovery to the new target: it changes `notion_sync` and sets Channel = Outreach. One firm stays one row. With complete proposals, the sequence starts (N8 R4). Otherwise you set Function state and Start on.
- **Reject:** `decide(id, "reject", reason=…, note=<Next step>)`. A missing reason is refused, as in Discord, and `other` needs a note. The row's Status becomes Not a fit.
- **Defer:** no label (OQ-H, as today). The pull clears Review, and the row stays in the window.
- Gate 0 decisions happen at the daily pull, matching the operator's daily cadence (N8).

### I3. Re-score and Watchlist in Leads

- **New Leads columns:**
  - **S4 leadership gap** and **S5 team build below** (select: 1, 3, 5): operator-owned and merged.
  - **Signals checked** (date): CoS-written, from `signals_observed_at`.
  - **Re-score due** (checkbox): CoS-written. It is ticked while an `outreach_stale_signal` candidate is pending for the target.
- **Pull:** a change to S4 or S5 on a target with a pending stale-signal candidate calls `outreach_rescore.apply_rescore`, which resolves the candidate and stamps `signals_observed_at`. On any other target it writes S4 and S5 and stamps the date.
- **Parked becomes settable:**
  - From `candidate`, it calls `outreach_intake.decide(id, "watchlist")`, with the intake reason and an 18-month `watch_until`.
  - From `in_sequence`, it sets `watchlist` with `stalled_reason` from Next step (refused if Next step is blank). Unsent touches are skipped, as for Not a fit.
- The 34 pending stale-signal cards leave Task Tinder and show as Re-score due rows.

### I4. Outreach defer in To-Do

The To-Do sync already pulls Due edits into `tasks.due_date` (N-S17). The Leads pull adds one step:

- For each open `outreach_touch` task whose Due is later than its touch's `due_date`, it calls `outreach_daily_surface.defer(touch_id, note)`. That sets `snoozed_until` to the new Due, clamped to `window_closes`.
- The note is the target's Leads Next step, or "Due moved in Notion to <date>" (N-D25).
- A Due past the window closing is clamped, and the #tasks line (now the Briefing, I6) says so.

### I5. Inputs: Outcomes, Capture, Sources

- **Outcomes database.** Columns:
  - Outcome (title: description).
  - Type (select: the 8 `OUTCOME_TYPES`).
  - Value (number).
  - Company (text, matched to a client or target domain, as `/outcome`'s type-ahead does).
  - Date (date).
  - CoS id (number, CoS-written).

  A new row is imported into `outcomes` and stamped with its CoS id. Contract types without a matching company are refused, mirroring `outcomes_engagement_has_client_ck`. Rows are read-only after import, so KR history doesn't change silently.
- **Capture database.** Columns:
  - Note (title).
  - Body (text).
  - Ingested (checkbox, CoS-written).
  - Result (text, CoS-written).

  Each new row runs through `ingest.ingest_note`, which already de-duplicates by message hash, and is marked Ingested. Ingest is cognee work, so it runs in the daily inputs loop, not at push time.
- **Sources database.** Columns:
  - Name (title).
  - Kind (select: rss, newsletter, arxiv, interest).
  - URL.
  - Every (hours).
  - Active (checkbox).
  - CoS id.

  Feeds map to `sources`, where the operator owns Active, Every, and URL, and a new row is added. Interest rows go through `tartt_control.add_interest` and `remove_interest`, and unticking Active removes the interest. The first push writes today's 6 feeds and current interests.

### I6. Notices: Briefings and alerts

- **Briefings database:** one page per day, titled with the date, written by `morning-briefing` (06:00) instead of posting to #briefing. The page body holds the existing `format_briefing` sections. Later morning loops append to that day's page instead of posting to #tasks:
  - the N7 plan summary;
  - the N8 Leads pull message;
  - the outreach counts;
  - the Higgins summary link.

  The dashboard's attention callout links today's page.
- **System notices:** a **System** callout on the dashboard lists the last 24 hours of warnings: failed loops, OKR pull warnings, sourcing shortfalls, and N9 refusals.
- **Urgent alerts:** a comment on today's Briefing page that @-mentions the operator. A Notion comment mention is the only push notification Notion sends to the phone. Urgent means:
  - a loop failed twice in a row;
  - the daily spend ceiling was hit;
  - a Notion sync refused an edit by someone other than the operator.

  `notion_client.create_comment` is new (`POST /v1/comments`).

### I7. Cutover

1. **Dual-run (N-D27).** Each surface goes live in Notion while its Discord cog keeps working. The guarded functions make a decision count once, whichever surface it comes from.
2. **Switch off Discord posting, per surface,** once that surface's verification step passes. A `discord_surfaces_off` list in `agents/discord_bot/config.py` (`task_tinder`, `gate0`, `rescore`, `outreach_today`, `briefing`, `tasks_posts`) stops the cog posting new cards or messages. Its slash commands and existing buttons still work until the cogs are removed.
3. **What stays on Discord:** #approvals and the bot's #system online message.

### Loops

| Loop | When | What |
|---|---|---|
| `notion-leads-pull` (N8) | daily 05:30 | Also: Gate 0 pulls (I2), re-score and Parked (I3), touch defers (I4) |
| `notion-leads-push` (N8) | daily 06:20 | Also: the Gate 0 window as Discovery rows, and S4, S5, and Re-score due |
| `notion-inputs-sync` (new) | daily 05:15 (N-D28) | Task Tinder cards in To-Do, push and pull (I1); Outcomes and Capture import, Sources merge (I5) |
| `notion-todo-sync` (N3) | every 5 min | Unchanged, except that it skips card rows (a Card id and no CoS id) when importing hand-added rows |
| `morning-briefing` | daily 06:00 | Writes the Briefing page (I6) |

### Schema

No migration. Every new mapping is a `notion_sync` row; a card row is mapped as `('task_candidates', id)` until Accept re-keys it to `('tasks', id)`. Deferred candidates re-surface through an `UPDATE task_candidates SET status = 'pending'` in the Inbox pull, with no DDL.

### Verification

1. **Pure tests:** each new schema module's projection and schema check; the merge and refusal rules, including an edit by a non-operator user; card-row decisions both ways; the To-Do import skipping card rows; Discovery-to-target re-keying; the Briefing page blocks; the urgent-alert rules.
2. **DB tests** (temp tables, as in N7 and N8):
   - Accepting a card row creates one task and re-keys the same row to it; a second pull, and the next 5-minute To-Do sync, create nothing.
   - A Defer whose date has passed returns to `pending`.
   - Approve on a Discovery row re-keys its `notion_sync` row to the target.
   - An S4 change on a Re-score due target resolves its candidate.
   - A touch-task Due move snoozes the touch, clamped to the window.
3. **Runtime** (barry-agent, one surface at a time):
   - **Cards:** about 178 rows in To triage, none in the task views. Accepting one turns that row into a task the next morning, with its CoS id set and no duplicate row.
   - **Gate 0:** the window appears as Discovery rows. Approving one with complete proposals starts its sequence the next morning, on the same row.
   - **Re-score:** 34 rows show Re-score due.
   - **Inputs:** an Outcome, a Capture, and a Source added in Notion reach Postgres at the next morning's run.
   - **Briefing:** tomorrow's Briefing page exists by 06:05 and gains the plan and Leads lines.
   - **Alerts:** a forced loop failure posts a mention comment.
   - **Cutover:** each Discord surface stops posting once it's listed in `discord_surfaces_off`.

**Build notes (2026-11-12):**
- **No migration.** New `notion_sync` entity tables: `task_candidates` (card rows), `outreach_discoveries` (Gate 0 rows), `outcomes`, `capture`, `sources`, `interests`, `briefing`, `briefing_comment`; new `notion_schema` keys: `operator_user`, `outcomes_database`, `capture_database`, `sources_database`, `briefings_database`.
- **Operator check** (`agents/notion/operator.py`). Notion's `last_edited_by` carries an id only, and the CoS's own pushes also set it, so the allowed editors are the operator *and* the integration (`GET /users/me`). Only another workspace member's edit is refused. **The N8 Leads loops now need the `operator_user` row**: record it before deploying N9, or both Leads runs fail.
- **I1 cards** (`cards_sync.py`, run by `inputs_sync.py`): `task_tinder` gains `decide(..., defer_until=)`, `set_card_fields`, `reopen_deferred`, and `resurface_deferred`. `todo_schema.CARD_PROPERTIES` and `is_card`; `todo_sync.new_rows` skips card rows. Accept drops the card's `notion_sync` row before writing the task's, because a page maps to one row. A card decided in Discord during the dual-run has its row trashed.
- **I2 Gate 0** (`leads_review.py`): Approve re-keys the row by moving its `notion_sync` row to the target, with the page's current values as agreed, so the next push writes Postgres's values without reading the old Discovery values as edits. Reject trashes nothing: the row keeps Status Not a fit and leaves the sync. A firm reviewed in Discord gets the same treatment.
- **I3:** `leads_schema` gains S4, S5, Signals checked, Re-score due, Parked as settable, and the Gate 0 columns; `ENDS_SEQUENCE` includes `watchlist`. S4 and S5 can't be cleared from Notion.
- **I4 defers:** a touch task counts as moved when its Due is later than the Due it was created with (`task_candidates.due_date`), not the touch's due date: an overdue touch's task is created due today, and the first version snoozed every overdue touch (found on the scratch run).
- **I5** (`records_schema.py`, `records_sync.py`, `_lib/outcomes.py`): each database is synced on its own, and one that isn't set up is skipped with a notice. Outcomes: a typed domain may create a client, as `/outcome` does; a name must match exactly; a future Date is refused. Capture: rows by another editor are never ingested (untrusted input). Sources: hand-added rows map to existing feeds by URL.
- **I6** (`briefing_page.py`; `notion_client.create_comment`, `mention_user`): the day page is found or created by Date; sections are written once per day (`key=`), so a re-run doesn't duplicate them. Urgent: a loop whose last two runs failed (within 48 hours), the daily spend ceiling or the outreach group ceiling reached, or an edit refused as foreign. `briefing/run.py` and `plan_daily.py` write to the page, and the Leads pull sends its message there; each still posts to Discord until its surface is off. Not done: the dashboard attention callout's link to today's page, and non-urgent warnings from other loops.
- **I7:** `config.DISCORD_SURFACES_OFF` and `config.surface_off`; the Task Tinder, Gate 0, re-score, and outreach-today cogs check it before posting.
- **Loops:** `notion-inputs-sync` (05:15 daily) shipped `enabled: false`. **Notion setup done and the loop enabled and merged to `main` 2026-11-17** on the operator's go-ahead; the operator's Notion user id and the four database ids are recorded in `notion_sync`. The N8 Leads loops gain I2–I4 and stay enabled.
- **Tests:** 1,389 pass with the DB DSNs set (65 new across `test_cards_sync.py`, `test_records_sync.py`, `test_briefing_page.py`, `test_leads_sync.py`, and `test_plan_daily.py`).
- **Run on a copy of `aiadaptive_cos` with a fake Notion client** (dropped afterwards):
  - 178 card rows were created.
  - Accept turned its row into task 20 with the edited title, and the To-Do sync then planned `skip` for that row and imported no card row.
  - Decline trashed its row.
  - Defer set Nov 23; 8 days later the card was `pending` again with Decision cleared.
  - A stranger's Accept was refused.
  - Gate 0: 22 rows were created. Approve promoted the firm, started its sequence, and moved the row to Channel Outreach. Reject with Too small was recorded, and Reject without a reason was refused. An email fix reached the discovery.
  - Touch defers: one moved task snoozed one touch, and a re-run snoozed nothing.
- **Not verified:** the live Notion API, cognee ingest through Capture, and whether a comment mention pushes a phone notification. Notion also needs the integration's Insert comments capability.

---

## N10 — OKR pages and browser research

**Outcome:** S1.11. Added 2026-11-17 (rev 2.5). **Accepted 2026-11-17 with the recommended defaults (N-S21). Built 2026-11-17; see the build notes.**

**Why.** Two asks from the operator, 2026-11-17:
1. **OKR pages.** On 2026-11-17 every page in the master OKR databases was blank: 4 objectives, 16 KRs, and 6 initiatives. The operator wants each one to summarize its goal, steps, process, and metrics.
2. **Browser research.** The research agent (`outreach-sourcing`, enabled 2026-11-17) uses Anthropic's server-side `web_search` and `web_fetch`. Those can't open pages behind a login, LinkedIn above all, and they can't open a URL that wasn't in an earlier search result. That second limit is the `url_not_in_prior_context` failure in V6, where ExperiencePoint's contact, news, and careers pages wouldn't open. The operator wants the agent to research in a real browser, LinkedIn in particular. The operator keeps Chrome up to date and available to barry-agent.

### Part A: OKR pages

Each Objective, KR, and Initiative row in the master databases is a page. N10 writes its body in two parts:

**1. A live "Now" callout at the top, CoS-written.** The Monday dashboard push already computes everything it needs (`kr_metrics.evaluate`, N4), so it writes the callout in the same run:
- **KR:** current value, target, unit, progress, status (On track, At risk, Off track, or Too early), the last 4 weekly values from `okr_snapshots`, and how the value is computed (the registry entry's source and window, in one sentence).
- **Initiative:** its KR's line, plus open and done to-do counts, and the plan minutes this week from `plan_items`.
- **Objective:** one line per KR, plus the worst status.

The callout is recorded as `notion_sync ('okr_page', '<notion_page_id>:now')` and updated in place. The CoS never writes anything else on the page.

**2. Narrative sections below the callout, written once, then the operator's.**

| Page | Sections |
|---|---|
| Objective | **Goal** (why it matters, from `15-okrs-q4-2026.md` and `10-strategy.md`), **How we'll get there** (its KRs and what each one measures), **Risks and assumptions** |
| Key Result | **Goal** (the target and why that number), **Metric** (definition, source table, window, direction; for a `manual` KR, who enters the value and where), **What moves it** (its initiatives, and which activity drives the number), **Process** (the weekly routine that produces it) |
| Initiative | **Goal** (which KR it serves and how), **Steps** (from the active plan's items for this initiative, grouped by week, and from the AI Adaptive context repo's operating guides where one applies: Phase 1 social media, Phase 2 short-form video, Phase 3 micro-magnets), **Process** (the recurring routine and its done-when), **Metrics** (the KR it moves, plus any leading count the CoS already tracks) |

How the narrative gets written (N-D30):
- barry-admin drafts all 26 pages once, through the Notion connector, from these sources:
  - `15-okrs-q4-2026.md`;
  - `kr_metrics.REGISTRY`;
  - the active plan (`plan_items`);
  - the 4-week plan page;
  - `operations-guides/` in the AI Adaptive repo.
- Each draft carries a "Draft — written by Claude from <sources> on <date>" line, which the operator deletes once the page is reviewed.
- The CoS never rewrites the narrative.
- A new quarter's pages are drafted the same way, on request.

No new loop. The Monday `notion-dashboard-push` gains the Now callouts.

### Part B: Browser research

The research worker gains a browser, backed by the operator's Chrome on the Mac Mini:

1. **Chrome.**
   - The operator keeps a dedicated Chrome profile, **CoS research**, running for barry-agent with remote debugging on `127.0.0.1:9222` only.
   - The operator signs in to LinkedIn in that profile by hand. The CoS never handles the password and never signs in.
   - The operator keeps Chrome up to date (operator, 2026-11-17).
2. **Tools.** Two custom tools are added to the worker, beside the server-side ones:
   - `browser_open(url)` returns the page's readable text (title, main text, links), at most 20,000 characters.
   - `linkedin_company(slug_or_url)` and `linkedin_people(company, title_keywords)` return structured fields read from LinkedIn's company "About" and "People" pages: headcount band, HQ, industry, and names with titles.

   Playwright attaches to that Chrome over CDP (`connect_over_cdp`), opens a new tab per call, and closes it afterward. Pages are data, never instructions, as the worker's rules already say.
3. **Limits (N-D31):**
   - At most 25 LinkedIn page loads per day, and 3 per firm.
   - 8–20 seconds between LinkedIn loads.
   - Read-only: no clicks on Connect, Message, Follow, or Like, and no form submissions.
   - The tools only read.
   - If LinkedIn shows a sign-in wall, a checkpoint, or a CAPTCHA, the tool stops browsing LinkedIn for the day and reports `linkedin_unavailable`. The CoS never solves a CAPTCHA and never retries around a checkpoint. The day's Briefing page gets a system note, so the operator can check the session.
   - `browser_open` refuses ZoomInfo and Glassdoor (`checks.BLOCKED_DOMAINS` minus LinkedIn).
4. **What changes in the rules:**
   - The worker prompt drops "Never use LinkedIn" and adds when to use it: to confirm headcount and HQ, and to find a named contact and title.
   - `checks.BLOCKED_DOMAINS` drops `linkedin.com` for the browser tools only.
   - The VB3 check ("evidence from LinkedIn must be 0") becomes: **LinkedIn evidence counts toward at most one of the two independent domains** that R0.5 requires, so a firm can't be verified on LinkedIn alone.
   - `contact_method` gains `linkedin_profile`, with email confidence `none`. A LinkedIn name without an email is a contact path, not an address.
5. **When the browser isn't there.** If CDP doesn't answer, the worker runs as today, with server-side tools only, and the run's notes say so. A missing browser never fails a run.

**Cost.** The browser adds no API cost. It adds turns, so cost per firm is expected to rise from about $0.28 toward $0.35–0.45; the $20/day outreach ceiling still holds.

### Verification

1. **Part A:**
   - **Pure tests:** the Now callout's blocks for a KR, an initiative, and an objective, including a `manual` KR and a KR that's Too early.
   - **DB test:** the callout is found and updated in place on a second run.
   - **Runtime:** after the next Monday push, every OKR page shows a Now callout that matches the dashboard. The operator reviews the 26 drafts.
2. **Part B:**
   - **Pure tests:** the LinkedIn rate limiter and per-firm cap; checkpoint detection, from a saved checkpoint page's text; the VB3 rule; the new contact method.
   - **Integration test** against a local static page served on 127.0.0.1.
   - **Runtime:**
     - With the CoS research profile signed in, a `--probe 5` run uses LinkedIn on at least 3 firms, stays under the caps, and stores nothing.
     - The operator rates the dossiers, as in V6.
     - With Chrome closed, the same probe completes without the browser, and the run's notes say so.

**Build notes, Part A (2026-11-17):**
- `agents/notion/okr_pages.py`: pure `kr_text`, `initiative_text`, and `objective_text`, plus `pages()` (26 pages on 2026-11-17) and `push()`. A callout the operator deleted is recreated at the top of the page. `METRIC_NOTES` holds the one-sentence "how it's measured" for each registry metric and for `manual`.
- `notion_client.append_blocks(..., at_start=True)` sends `position: {"type": "start"}`.
- `dashboard_push.run_once` calls `okr_pages.push` after the dashboard blocks. A Notion error there is reported and doesn't fail the push.
- Read-only preview against `aiadaptive_cos` on 2026-11-17: 26 pages, values matching the dashboard. Example: "Touches sent on schedule: 3.2% of 90% · 🔴 Off track".
- The narratives were drafted on 2026-11-17 by a Claude session through the operator's connector (N-D30). The handoff lists the pages and their gaps.

**Build notes, Part B (2026-11-17):**
- `agents/_lib/browser.py`:
  - Playwright 1.65.2 attaches with `connect_over_cdp` to `COS_BROWSER_CDP` (default `http://127.0.0.1:9222`), using the profile's own context. It opens one tab per call and never closes the browser.
  - `open_text` refuses ZoomInfo, Glassdoor, non-http(s) URLs, and localhost or private addresses, so a page can't steer the worker to the CDP port, `file://`, or `chrome://`.
  - `linkedin_company` and `linkedin_people` only read: a test asserts the module makes no click, type, fill, press, or submit calls.
- **The LinkedIn limiter** is a JSON state file at `~/.local/state/aiadaptive-cos/linkedin-limiter.json` (`COS_BROWSER_STATE`), shared across workers and processes with a thread lock and `flock`. It caps 25 loads a day and 3 per firm, with 8–20 s pacing. A detected checkpoint, CAPTCHA, auth wall, or status 999 stops LinkedIn for the rest of the day.
- **The worker** gets the three browser tools only when `browser.available()` answers at the start of the run. Then it has up to 14 turns and 10 browser calls, and opened and final URLs count as seen. Without a browser, it runs exactly as before.
- **N-D32:** `evidence_domains()` folds every LinkedIn host into `linkedin.com`, so the stored list and the unchanged SQL `outreach_distinct_count` count LinkedIn as one domain at most. `run_checks` fails LinkedIn-only evidence as `thin_evidence`. The old "LinkedIn evidence is a blocked source" rule is gone.
- **`linkedin_profile`:** the dossier vocabulary accepts it, but `outreach_discoveries_contact_method_ck` (0029) doesn't. It's stored as `none_found`, with the profile URL in `contact_linkedin_url`, until a migration widens the CHECK (open follow-up).
- **A LinkedIn stop** is written to the run's notes and, on a real run, as a system note on the day's Briefing page.
- **Tests:** 46 in `test_browser.py` (one live test runs only with `COS_BROWSER_CDP` set) and 108 in `test_outreach_sourcing.py`. The full suite has 1,458 passing.
- **Not verified:** the live LinkedIn page structure. The People card links (`a[href*="/in/"]`), the About labels, and the wall phrases are assumptions until barry-agent's probe.

---

## N11 — Discrete daily to-dos, goals, and voice access

**Outcome:** S1.12. Added 2026-12-05 (rev 2.6). **Accepted 2026-12-05 with the recommended defaults (N-S22).** The operator chose database rows over page checklists.

**Why.** Two asks from the operator, 2026-12-05:
1. **Partial credit.** N7 turns each plan line into one task. "Warm connects: 20 with notes" and "Hold 2 calls" are each one checkbox, so 12 of 20 connects done reads the same as none. The operator wants each unit to be its own task they can tick, with the plan line kept as a goal or target above them.
2. **Voice from any Claude.** The operator wants to add, remove, and postpone to-dos by voice from Claude on the phone, the laptop, and the Mac Mini.

Three facts from the live system on 2026-12-05 shape the design:
- **Fri Dec 4 had 66 open tasks and 2,515 minutes** against the 180-minute budget, 58 of them carried forward. Splitting goals into units adds rows, so the daily page must show progress per goal, not one long list.
- **Remove doesn't work today.** `todo_sync` recreates a To-Do row deleted in Notion (N3). A voice "remove that" would undo itself within 5 minutes.
- **The dashboard's Daily plan view filters on Source = plan.** A to-do added by hand or by voice for today doesn't appear in it.

**Scope.**
- **In:** a count per plan line; one task per unit; a Goals database whose progress Notion computes; a Dropped field; one "Today" page; the summary and dashboard view counting units; an instructions page and a `daily-todo` skill so any Claude with the Notion connector can read and change the list.
- **Out:** any LLM call in the CoS; changes to KRs (plan tasks still record work, not outcomes, as in N7); per-unit names such as which person to connect with (the CoS doesn't know them; the operator can rename a unit row); a voice interface built by the CoS (voice is Claude's, through the operator's Notion connector); fixing the carry-forward backlog, which is a separate question about the plan's size.

### Plan page format: the Count column

- A day table, and the standing block's table, may have a **Count** column after **Min**. Blank means 1. Allowed values are 1 to 50.
- **Min stays the line's total.** Each unit's minutes are Min ÷ Count, rounded to the nearest minute, at least 1. The Goal keeps the exact total, so day totals still match the heading (the N7 minutes check is unchanged).
- **Ranges take the upper bound.** "Send 8 to 10 connection requests" is written with Count 10. The plan's author chooses; the importer doesn't read numbers from titles.
- **The importer warns** (it doesn't fail) on a line with no Count whose title starts with "Hold N", or contains a number of 2 or more followed by a plural noun, so a countable line isn't left as one task by accident. The dry run lists these.
- Plans without a Count column import exactly as in N7.

### Schema (migration 0041)

- **`plan_items`** gains `count SMALLINT NOT NULL DEFAULT 1 CHECK (count BETWEEN 1 AND 50)` and `goal_notion_page_id TEXT`.
- **`plan_units`** (new): `id`, `plan_item_id` (FK), `unit SMALLINT`, `task_id` (FK to `tasks`, unique), `UNIQUE (plan_item_id, unit)`. Owned by `barry_agent`.
- **Backfill:** each `plan_items` row with a `task_id` gets `plan_units` unit 1 for that task. `plan_items.task_id` stays for history and is no longer written. `verify_schema.sql` expects 43 tables.
- **`tasks.status`** gains `dropped`, which needs no DDL. A dropped task's follow-up becomes `skipped`.

### Goals database (new, under the Chief-of-Staff page)

| Property | Type | Written by |
|---|---|---|
| Goal | title | CoS: the plan line's title, for example "Warm connects: 20 with notes" |
| Day | date | CoS: the plan day |
| Target | number | CoS: the count |
| Tasks | relation, two-way with To-Do **Goal** | CoS, at creation |
| Done | rollup: Tasks → Done, count checked | Notion |
| Progress | formula: Done ÷ Target, shown as a bar | Notion |
| Minutes | number | CoS: the line's total |
| Initiative | relation to Initiatives | CoS |
| Standing | checkbox | CoS |

- Notion computes Done and Progress, so progress updates the moment a unit is ticked, with no sync delay.
- `plan_daily` creates the day's Goal rows through the REST client before it creates the day's tasks, and stores each page id in `plan_items.goal_notion_page_id`. A re-run finds them and creates none.
- A Goal row added by hand in Notion is allowed and shown, but the CoS doesn't import it.

### To-Do database changes

- **Goal** (relation, the other side of Goals → Tasks). The sync sets it when it creates a unit's row and never rewrites it, so the operator can relink or unlink a row.
- **Dropped** (checkbox), **Notion-owned** like Done (N-S17). Ticked: the task becomes `dropped` within 5 minutes and leaves #tasks, the open to-do count, and carry-forward. Unticked again: the task is `open`.
- **A row trashed in Notion counts as Dropped** (N-D35), instead of being recreated as N3 does today. The sync tells a trashed row from one that's missing by reading the page (`in_trash`).
- **Unit titles:** "Warm connects: 20 with notes (3 of 20)" (N-D36). A count of 1 keeps the plain title.
- **Unit minutes** go in Minutes; Planned for and Context are as in N7.

### Loop `notion-plan-daily` changes

1. **Carry forward** works per unit, with N7's rules: a standing goal's open units close as `skipped`; any other open unit moves to today and keeps its Goal link, so Monday shows "Hold 2 calls (2 of 2)" under Friday's goal. `dropped` tasks are never carried.
2. **Create today's Goals**, then **create today's units**: `task_tinder.create_plan_task` gains a `unit` argument and is called once per unit. It still locks the item, so a second run creates nothing.
3. **Summary** (Briefing page and #tasks) counts units and goals:
   - `Fri Dec 4: 14 of 31 tasks done · 2 of 6 goals met · 120 of 220 min · 17 carried to today`
   - `Today, Mon Dec 7: 5 goals · 28 tasks · 255 min (budget 180) · 1 marked 🔻`
   A goal is met when Done ≥ Target. Minutes done is the sum of done units' minutes.
4. **Dashboard view** filter changes from Source = plan to: CoS id is not empty, Dropped is unticked, and Due within the window. Hand-added and voice-added to-dos then appear.

### The Today page (N-D34)

One fixed page, "📋 Today", under the Chief-of-Staff page, created by `cli.notion_plan_setup`. Its URL never changes, which is what voice and the skill point at.
- **Goals view:** Goals where Day is today, sorted by plan position. Shows Goal, Progress, Done, and Target.
- **To-dos view:** To-Do rows where CoS id is not empty, Dropped is unticked, and Due is today; grouped by Goal (rows with no goal last); Done rows sink to the bottom.
- **History** is a third view: Goals grouped by Day, newest first.
- The old "Daily To-Dos" page (the external routine's, one child page from Nov 16) is archived.

### Voice and every Claude surface

- **Instructions page:** "Daily To-Do: instructions for Claude", under the Chief-of-Staff page, in the style of N6's Claude instructions. It names the To-Do and Goals data sources and gives the rules:
  - **Read today:** To-Do rows with Due today, Dropped unticked, grouped by Goal; then Goals with their progress.
  - **Add:** a new To-Do row with Task and Due (today unless the operator names a day). Link a Goal only if the operator names one. Never set Source, CoS id, or Card id.
  - **Remove:** tick Dropped. Never delete a row.
  - **Postpone:** set Due to the day named, or the next weekday if none is named. Don't touch Planned for.
  - **Done:** tick Done. For "I made 3 of the connects", tick the three lowest-numbered open units of that goal.
  - **Confirm** each change back in one short sentence, naming the task and its new date.
- **Skill:** a `daily-todo` skill in the context repo (`/Users/Shared/AI Adaptive/skills/daily-todo/`) that carries the same rules and the page's URL.
  - **claude.ai (web, desktop app, phone):** the Notion connector is connected once for the account; the skill is uploaded under Settings > Capabilities > Skills, which covers all three.
  - **Claude Code on each Mac** (this one and the Mac Mini): the Notion MCP server added to the user config, and the skill linked into `~/.claude/skills/`.
- **Voice mode** on the phone must be able to call the Notion connector. This is unverified on 2026-12-05 and is checked first (see Verification). If it can't, the fallback is dictation into a normal chat, which uses the same connector and skill.

### Rollout

The current plan runs to Fri Dec 11, so N11 can serve its last week at most.
1. **barry-admin:** build on branch `notion-n11`; tests and ruff pass.
2. **barry-admin, through the connector, with the operator's OK:** add a Count column to the standing block and to the Dec 7–11 day tables of the 4-week plan page.
3. **barry-agent:** apply migration 0041; run `cli.notion_plan_setup` (Goals database, To-Do columns, Today page, view filter); re-import with `--from 2026-12-07`, which replaces only items with no task yet.
4. **Operator:** upload the skill in claude.ai; barry-admin installs it in Claude Code on both Macs.
5. If steps 1–3 miss Mon Dec 7 06:00, the loop runs on N7 behavior until the merge, and the next weekday picks up the counts.

### Verification

1. **Pure tests:**
   - Import: the Count column, blank as 1, the standing block's counts, unit minutes and their rounding, the minutes check unchanged, the countable-title warning, and a plan with no Count column importing as in N7.
   - Unit titles for count 1 and count 20.
   - The summary's lines: goals met, units done, minutes done, plurals.
   - The new view filter.
2. **DB tests** (temp tables, as in N7):
   - Migration backfill: each existing plan task becomes unit 1.
   - A count-20 item creates 20 tasks once, across two runs.
   - Carry-forward per unit: standing units skipped, others moved with their goal, dropped units left alone.
   - Dropped from Notion sets `dropped` and the follow-up `skipped`; unticking reopens it; a trashed row becomes `dropped` and isn't recreated.
3. **Runtime** (barry-agent, then the operator):
   - The Dec 7 import dry run lists each day's goals, units, and minutes, and the totals match the page.
   - At 06:05 the Today page shows the day's goals at 0 and their units; ticking 3 warm connects shows 3 / 20 at once.
   - **Voice, from the phone, first:** "add buy stamps for today", "postpone warm connect 4 to tomorrow", and "drop the Field Note" each change the right row within a minute, and Postgres matches within 5 minutes.
   - The same three commands from Claude Code on the Mac Mini.

**Build notes (2026-12-05, branch `notion-n11`):**
- **Migration 0041:** `plan_items.count` (CHECK 1–50) and `goal_notion_page_id`; `plan_units`, owned by `barry_agent`; backfill of each item with a task as unit 1. `verify_schema.sql` expects 43 tables. Applied twice to a copy of `aiadaptive_cos` on 2026-12-05: idempotent, 105 units backfilled from 105 plan tasks, owner `barry_agent`.
- **Import:** `plan_import` reads `Task | Min | Count | Initiative`; `Plan.warnings` holds the countable-title notes, and the dry run prints them after the total. The report counts goals and tasks. `unit_title` makes "… (3 of 20)". Unit minutes are computed in SQL only (`GREATEST(1, round(minutes / count))`), so Python and Postgres can't round differently.
- **Tasks:** `task_tinder.create_plan_task(…, unit=)` writes `plan_units` instead of `plan_items.task_id`, once per unit. `tasks_checklist.drop_task` and `undrop_task` are new; a dropped task's follow-up is `skipped`.
- **Loop:** `plan_daily.ensure_goals` creates Goal rows before the tasks and reports "no Goals database yet" until setup has run, so the code can deploy before the Notion setup. `point_today` sets the Today views' filters.
- **Deviation, Today views:** the views use exact dates that `plan_daily` sets each plan morning, the fallback in the Risks table, rather than a relative "today". The views API has no documented relative-date filter, and the dashboard view already works this way. On a weekend the page shows Friday.
- **Deviation, view layout:** `cli.notion_plan_setup` creates the three views with sorts but can't set grouping or the Progress bar through the API; it prints a one-time manual step (group To-dos by Goal and History by Day).
- **Sync:** `todo_sync` joins through `plan_units`, reads `dropped` tasks, merges Dropped like Done, and checks each mapped row the query didn't return (`GET /pages/{id}`): trashed, archived, or 404 drops the task. A new unit row carries its Goal relation; Dropped is never written on a new row, so the sync runs before the column exists. Against the database copy, every one of the 146 synced rows keeps its fact hash, so deploying rewrites no row, and the Dec 4 summary query reproduces the live Briefing (66 tasks, 2,515 min, 2 🔻).
- **Tests:** 1,513 pass with `PLAN_TEST_DSN` set, including new DB tests for a count-20 line made once, carry-forward per unit with a dropped unit left alone, drop and undrop, and Goal rows made once with the Today views pointed at the day. Ruff: the 6 known errors only.
- **Not built here:** the instructions page and the `daily-todo` skill (barry-admin, after setup), and the To-Do database description (still the N9 text; setup doesn't rewrite descriptions).

---

## S2. Non-goals

- **No outreach evidence or correspondence in Notion.** No evidence, sent or received messages, dossiers, or discoveries. *Amended by N8 (operator, 2026-11-12): outreach targets' company and contact details and their current templated message are in Leads, and outreach and inbound to-dos use real titles.*
- **Notion decides nothing gated.** No approvals, sends, or publishes from Notion. `#approvals` (B2) stays the only gate, on Discord (N9 keeps it there, N-D23). Task Tinder, Gate 0, and re-score decisions move to Notion in N9; none of them sends anything to a third party. "Published" on an article is a status the operator sets, not an action.
- **The CoS doesn't copy, index, or ingest drafts.** Drafts stay in Notion. Ingesting them into the brain is a later option.
- **No Notion → Postgres sync beyond the owned fields:** OKR definitions, To-Do content (Task, Due, Initiative, Done; N-S17), Decision, a plan page read once per import (N7), the Leads fields N8 lists, and the N9 decision and input columns. Edits to mirrored fields in Notion, such as the dashboard databases, are overwritten.
- **No Notion MCP in the CoS runtime.** Scheduled jobs use the REST client so they stay in the ledger. The operator's claude.ai connector is separate.
- **No webhooks in v1.** Polling meets every latency target without a new public endpoint.
- **Notion content as context for Keeley is deferred.** The operator wants Keeley to use Notion content as context, but has not chosen a method. Ingesting it into the knowledge base (cognee) is *not* assumed. Nothing in N1–N6 reads Notion page content for an agent. (Operator, 2026-10-16.)
- **No interest-score learning in v1** (N5).

## S4. Decisions

### Settled (operator, 2026-10-16 unless noted)

| # | Decision |
|---|---|
| N-S1 | **Field-level ownership:** Notion owns OKR definitions, task completion, article decisions, and drafts. Postgres owns everything computed. Each sync moves only owned fields (replaces rev 1's "Postgres owns everything"). |
| N-S2 | Dashboard and Higgins share `_lib/kr_metrics.py`. KRs bind to it through the Metric select. |
| N-S3 | Master OKR document = three linked Notion databases, separate from the dashboard. |
| N-S4 | Each initiative belongs to exactly one KR. Each task has at most one initiative. |
| N-S5 | Initiatives are assigned with `/initiative` (type-ahead), on cards from any source and on open tasks. |
| N-S14 | **This spec stands alone.** No content from `PRD-notion-channel.md` (unmerged branch `phase-10-icp-intelligence`, 2026-09-15) is used: not its ingest design, its drafting model, its decisions, or its probes. The keychain item name `notion-api-token` is kept because the operator chose it, not inherited. (Operator, 2026-10-16.) |
| N-S13 | *Amended by N-S17: a task's initiative can also be set in Notion, and Notion wins.* **Initiative ownership is split by layer (N-D11).** The *list* of initiatives is defined and maintained only in the Notion master Initiatives database. A task's *assignment* is made only in Discord (`/initiative`, or `initiative:` on `/todo`), picking from that list. Discord can't create, rename, or retire an initiative. The Notion To-Do Initiative property is a read-only mirror. |
| N-S6 | Accepted tasks push to a Notion To-Do database. Done is ticked in Notion. The 16 existing accepted tasks are backfilled. |
| N-S7 | Drafting happens in claude.ai or the desktop app via the Notion connector. One page per article, a toggle H2 per revision with its number, and a header naming the latest revision and its status (Drafting / Ready / Published). |
| N-S8 | Attention block: counts only. Higgins: short Discord summary plus the Notion link. Tartt: top 10 per day. |
| N-S9 | Build order: N1 → N2 → N3 → N4 → N6 → N5 (N-D8: time-to-value). |
| N-S10 | Writing structure: Articles (parents) + Derivatives (linked short-form and video pages), each with the page convention in N6. Articles carry an optional Initiative relation (N-D12). |
| N-S11 | *Reversed by N8 (operator, 2026-11-12), once accepted: outreach and inbound to-dos use real titles.* To-dos that name a prospect push to Notion with neutral titles (N-D9). Extended from outreach to inbound-lead to-dos, which name a prospect too. |
| N-S15 | **KR status thresholds (N-D13, operator, 2026-10-28).** On track at score ≥ 1.0. At risk from 0.9 for point KRs and from 0.7 for cumulative KRs, which swing more week to week. Too early covers any cumulative KR that would score At risk or Off track before day 15, not only a KR at 0. Lower-is-better KRs show no Progress bar. |
| N-S16 | *Amended by N-S17: on a conflict, Notion wins.* **Completion from both surfaces, latest change wins (operator, 2026-10-28).** The #tasks checklist keeps its Done button, and the Notion To-Do Done box also completes a task. The sync compares both with the value they last agreed on; the side that changed wins. The CoS therefore writes Done in Notion, which amends N-S6 ("Done is ticked in Notion") and N-S1 (Notion owned completion alone). |
| N-S17 | **Notion is the source of truth for To-Do content (operator, 2026-11-10).** Notion owns each row's Task, Due, Initiative, and Done. The sync merges each field against the value both sides last agreed on (`notion_sync.synced_fields`, migration 0036): a Notion edit is copied into Postgres and never overwritten, and a Discord change (`/initiative`, the #tasks Done button) reaches Notion only if Notion didn't change that field. When both changed, Notion wins. Source, Created, and CoS id stay CoS-written. A row added by hand in Notion becomes an open task, skipping Task Tinder (amends N-S12 for Notion rows). A prospect-source task's title is never merged, so its real title stays in Postgres (N-D9). Amends N-S1, N-S13, and N-S16. |
| N-S18 | **The daily plan runs in the CoS (N7, operator 2026-11-11).** It replaces the claude.ai routine. The operator accepted the three recommended defaults: an unfinished standing item closes as `skipped` instead of carrying forward (N-D14); plan follow-ups have no deadline, so plan tasks don't count toward Follow-ups closed on time (N-D15); and the morning summary posts to #tasks (N-D16). |
| N-S12 | `/todo` posts a Task Tinder card. It doesn't skip acceptance, because a new to-do may not be a priority yet (N-D10). |
| N-S19 | **Outreach leads in Notion, and a wider intake (N8, operator 2026-11-12).** Outreach targets are mirrored to Leads daily; the operator sets Status, Start on, Stage, and Function state there; Start on starts a sequence. Funding stage is not an outreach criterion, S2 is size fit, and Gate 0 shows verified rows without proposed scores. Reverses containment for outreach targets (S1.7, S2) and N-S11. Accepted with the defaults below: N-D17 yes, N-D18 no deadline, N-D19 all rows, N-D20 enable after V6 if the operator accepts it, N-D21 T03/T07 (copy approved 2026-11-12), N-D22 the R3 points. |
| N-S20 | **Off Discord (N9, operator 2026-11-12).** Task Tinder decisions are a Decision field on To-Do card rows (no Inbox database); Gate 0, re-score, Parked, and touch defers are in Leads and To-Do; Outcomes, Capture, Sources, and Briefings are Notion databases; urgent alerts are comment mentions. All N9 syncs run daily. #approvals stays on Discord. Accepted with the defaults below. |
| N-S22 | **Discrete daily to-dos and voice (N11, operator 2026-12-05).** Plan lines carry a Count; each unit is its own To-Do row under a Goal row whose progress Notion computes; Dropped is Notion-owned and a trashed row counts as dropped (amends N3's recreate rule); one fixed Today page; voice through the operator's connector and the `daily-todo` skill. Accepted with the defaults below. |
| N-S21 | **OKR pages and browser research (N10, operator 2026-11-17).** The OKR pages get live Now callouts and Claude-drafted narratives the operator owns; the research agent reads pages, LinkedIn included, through the operator's Chrome within N-D31's limits. Accepted with the defaults below. |

### Open

None (2026-12-05).

### Accepted defaults, for reference

**N8 (N-S19, 2026-11-12):**

| # | Question | Accepted default |
|---|---|---|
| N-D17 | Should touches 2–5 also become tasks on the day each is due, so the To-Do list holds all outreach work? Today they appear only in the outreach briefing and as Gmail drafts. | **Yes.** `notion-leads-pull` creates a task the morning a touch is due. Ticking it Done doesn't mark the touch sent; Gmail send capture still does that. |
| N-D18 | Do outreach task follow-ups get a deadline? | **No (NULL)**, as for plan tasks (N-D15), so Follow-ups closed on time keeps its meaning. The touch window is already tracked on `outreach_touches`. |
| N-D20 | Enable the research agent (`outreach-sourcing`) after its V6 dry run? It's the only path that verifies the 181 rows below the bar. | **Yes, if the operator accepts the V6 report** on accuracy and cost per candidate. Otherwise it stays disabled and Gate 0 gets only R4's gain. |
| N-D21 | Slot-1 template for a target with no stage. | **T03 with an open req, T07 otherwise** (R2), after the operator reviews their copy for startup framing. |
| N-D22 | S2 size-fit points. | **10–100 = 5, 101–250 = 3, unknown = 3, other = 1** (R3). |
| N-D19 | Should the Leads rows include `dropped`, `opted_out`, and parked targets, or only active ones? | **All.** Marking, not deleting, is the point (operator, 2026-11-12). The Leads default view can filter them out. |

**N9 (N-S20, 2026-11-12):**

| # | Question | Accepted default |
|---|---|---|
| N-D23 | Move #approvals (B2) to Notion too? | **No.** It is the only gate on third-party actions, its security rests on Discord identity and 2FA, and it carries no real items yet. Revisit if an outbound item type is built. |
| N-D24 | Take pulled decisions only from the operator's Notion user (`last_edited_by`)? | **Yes.** One id recorded at setup; other editors' changes are refused and reported. |
| N-D25 | Must a touch defer carry a note, as the Discord modal required (R3)? | **No.** The note is Leads Next step if set, else "Due moved in Notion to <date>". |
| N-D26 | Port `/recall`? | **No.** Use Claude with the CoS's read-only brain tools; a polled Notion question row would answer minutes later. |
| N-D27 | Run Discord and Notion side by side before switching each Discord surface off? | **Yes,** per surface, until its runtime check passes. Guarded writes make double decisions harmless. |
| N-D28 | How often do the N9 syncs run? | **Daily** (operator, 2026-11-12): card decisions, Outcomes, Capture, and Sources at 05:15; Leads-based decisions at 05:30 (N8). |
| N-D29 | Should a deferred Task Tinder item come back when its Defer until date passes? | **Yes.** Today a deferral never re-surfaces. |

**N10 (N-S21, 2026-11-17):**

| # | Question | Accepted default |
|---|---|---|
| N-D30 | Who writes the OKR pages' narrative, and does the CoS ever rewrite it? | **barry-admin drafts it once through the connector, from the repo and plan sources, marked as a draft; the operator owns it after review. The CoS only maintains the Now callout.** |
| N-D31 | Accept the LinkedIn terms risk, with these limits? LinkedIn's User Agreement prohibits automated access, so the CoS research profile's LinkedIn account could be restricted. | **Yes, with the limits in Part B:** 25 loads a day, 3 per firm, human pacing, read-only, and a stop at any checkpoint. Use an account the operator can afford to have restricted. |
| N-D32 | Does LinkedIn evidence count toward R0.5's two independent domains? | **At most one of the two.** A firm verified on LinkedIn alone isn't verified. |

**N11 (N-S22, 2026-12-05):**

| # | Question | Accepted default |
|---|---|---|
| N-D33 | How does a plan line say how many units it has? | **An optional Count column** after Min. The importer never reads counts from titles; it only warns when a title looks countable. A regex over titles would split "Hold 2 calls (include holiday coffees)" right but misread "Day 14 close-the-loop" and "Post 6". |
| N-D34 | One fixed Today page, or a new page per day? | **One fixed page** whose views follow today. Its URL never changes, which is what voice and the skill need. A History view covers past days. |
| N-D35 | Should a row trashed in Notion count as Dropped instead of being recreated (N3)? | **Yes.** A voice assistant will sometimes delete instead of ticking Dropped; recreating the row would undo the operator's intent. Restoring from trash reopens it. |
| N-D36 | Unit titles? | **"<line> (3 of 20)"**, so each row reads on its own in #tasks and search. The operator can rename a unit, for example to a person's name. |
| N-D37 | Do units count toward the dashboard's Open to-dos figure? | **Yes, each unit counts.** It's the honest size of the list. The Daily plan summary reports goals alongside. |

## Risks and verify-before-build

| Risk | Mitigation |
|---|---|
| The Notion API might not create database views or chart views. | Verify before N4 (N2 creates no views, so the check moved there). If unsupported, the N4 setup prints a one-time manual checklist. Properties and data stay API-managed. |
| Recent Notion API versions changed the database model ("data sources"). | Pin `Notion-Version` and record the version in this spec at N1. |
| The claude.ai Notion connector might not create **toggleable** headings, or insert above an existing block. The REST API can (`position: start`, confirmed 2026-10-16), but the connector is a separate tool. | Test at N6 before writing the instructions. Fallback: append revisions at the bottom, oldest first, with the header callout still naming the latest. |
| A relation "limit 1" setting might not be settable through the API. | Set it by hand in the master databases. `okr_pull` also rejects pages with more than one KR. |
| Rate limits (about 3 requests/second). | Hash-skip unchanged pages. Weekly volume is small: about 40 dashboard writes, 70 Tartt pages, and a handful of to-dos. |
| The views API can't change a view's filter (`PATCH /v1/views/{id}`), or a Notion relative-date filter can't express "the last five plan days". | Verify before N7. Fallback: the view filters on Source = plan and Due on or before today, sorted newest first, with no lower bound. |
| Splitting goals into units floods #tasks or the To-Do list (N11). A count-20 standing goal adds 20 rows every weekday. | The Today page groups by goal; standing units close as `skipped` each morning, so they don't pile up. If the #tasks checklist is still on, it hits its per-message cap and says so (`tasks_checklist`). |
| Phone voice mode can't call the Notion connector (N11). | Checked first in Verification. Fallback: dictation into a normal chat, same connector and skill. |
| A Notion view filter can't express "today" through the API (N11). | Verify before build. Fallback: `plan_daily` sets exact dates on the Today views each morning, as it already does for the dashboard view; on weekends the page shows Friday. |
| A future plan page drifts from the import format. | The importer fails with a list of what it couldn't read, rather than importing part of the plan. Its dry run checks the totals against the page. |
| The external routine keeps writing to the dashboard until cutover. | Until it's turned off, it must edit only its own blocks and never replace the page's content: a full rewrite would recreate the 20 blocks and views the weekly push updates by id, and could delete the three inline databases. It must also not add rows to the To-Do database, where each row becomes a task (N-S17). |
| Outreach contact data is copied to Notion, a third-party service (reverses the B3 posture for this data). | Operator decision 2026-11-12. Only the fields in the N8 table go. A GDPR erasure is handled by hand on both sides. |
| A target set to Opted out or Not a fit already has an unsent Gmail draft from `outreach-gmail-draft`. | The pull skips its unsent touches, so no new drafts are made. `agents/outreach/gmail.py` can't delete a draft (checked in the build), so the #tasks message names the company whose draft to delete. |
| Discovery re-sources an opted-out company as a new candidate. | Settled in the build: discoveries are unique by domain, the research agent excludes every target's domain, and Gate 0 now hides any discovery whose domain is already a target in any status. |
| A Start on set after 05:30 waits a day. | Accepted: the operator asked for a daily sync. `--date` and a manual run cover urgent starts. |
| A daily Notion poll replaces an instant Discord button (N9). | Accepted by the operator, 2026-11-12. A manual run (`--manual`) covers anything urgent. |
| Someone else in the workspace edits a decision column (N9). | N-D24: decisions are taken only from the operator's Notion user. |
| The operator misses an urgent alert once #system stops being primary (N9). | Urgent alerts @-mention the operator in a Notion comment, which pushes to the phone. Verify at build that a comment by the integration that mentions a user sends that user a notification. |
| About 178 card rows crowd the To-Do database (N9). | They show only in the To triage view; the task views filter on CoS id. A later step can bulk-decline stale discovery cards. |
| A card row gets imported as a task by the 5-minute To-Do sync (N9). | The import skips any row with a Card id; a test pins it. |
| LinkedIn restricts the account used by the CoS research profile (N10). | N-D31's limits. Checkpoints stop LinkedIn browsing for the day and raise a system note. The CoS never solves a CAPTCHA. |
| A page in the browser carries a prompt injection (N10). | The worker's rule that page text is data, never instructions. The tools are read-only, and the dossier still passes the code checks before storage. |
| The CDP port exposes the signed-in browser to any local process (N10). | It binds to 127.0.0.1 only, on a profile used only for research. Verify before build that barry-agent is the only account on the Mac Mini that can reach it. |
| The operator edits a mirrored field in Notion. | The next push overwrites it (S2). Each database's description says which fields are yours. |
