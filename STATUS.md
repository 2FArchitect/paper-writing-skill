# Project status file: `.paper-writing/status.json`

**What this is.** A specification, not an implementation. It defines a machine-readable record of
what has been done on one paper, so that the skill's startup can work out the next step from facts
on disk instead of relying on an agent to reconstruct the process from the mode files. Nothing in
this fork reads or writes the file yet. The spec is three files:

| File | Role |
|---|---|
| `status.schema.json` | JSON Schema (draft 2020-12). Three record shapes: unit, session, review. |
| `status.example.json` | A paper midway through Stage 3, valid against the schema. |
| `STATUS.md` (this file) | Field meanings, the conventional tree, derivation rules, routing rules, the `status.py` contract. |

The process the status tracks is the one reconstructed in `ORIGINAL-INTENT.md` §3. Each node of
that tree that represents work is a unit here. Section numbers written "§" below refer to this
file unless `ORIGINAL-INTENT.md` is named.

## 1. Design decisions

1. **One shape for every unit of work.** A stage, a section, a drafting pass, a checklist run and a
   figure step are all a `unit`: a status, the work sessions spent on it, the reviews it received,
   and child units. Nothing in the process gets a custom record.
2. **The file records what is done, not what is next.** There is no "current stage" field. The
   router (§6) derives the next step from the recorded facts and the paper's files. The user can
   always name a mode directly; the router only answers when nobody did.
3. **Hard facts only.** Timestamps, enumerated tokens, file paths, counts and hashes. No prose, no
   questions and answers, no claims. A brainstorming phase is "done, session from T1 to T2 by
   agent, evidence: notes/brainstorm-2026-11-11.md", not its content.
4. **Store only what cannot be derived.** Whether a file exists, whether a review is still
   current, whether every section is drafted: computed at read time (§5). Stored: that work was
   performed, when, by whom, and where the evidence is.
5. **Nothing edits the file directly.** Not a person, not an agent. Every write goes through
   `status.py` (§7), which validates against the schema, checks that evidence files exist and are
   non-empty, stamps the time itself, and appends the event to an append-only log. Scripts that
   produce facts (today `review.py`) call `status.py` themselves.
6. **Evidence is accepted, not judged.** `status.py` refuses a missing or empty evidence file and
   does nothing else with it. The independence that matters is that review results are recorded
   by `review.py` from the reviewer's output, never typed in by the drafting agent.
7. **Alternatives are units too.** Where the process offers a choice (story mode or brainstorming
   to create the project context; a separate related-work section or none; compression or not),
   each alternative is a unit and the one not taken is `skipped`. No separate "decisions" record.
8. **Process changes must not require schema changes.** Unit ids are free within a strict
   pattern (lowercase tokens, §3), so adding a brainstorming phase or renaming a story step changes
   the conventions in §4, not the schema. The schema version bumps only when a record shape
   changes. The pattern, the single shape and `status.py check` (§7) are what keep free ids from
   becoming a dumping ground.
9. **Paths are relative to the project root**, the folder that holds `.paper-writing/`. The paper's
   LaTeX folder, data folder, build folder and build script are recorded in `layout`, so no script
   assumes a workspace layout.
10. **It does not duplicate `project_context.md`.** That file holds content (identity, claims,
    venue, locked decisions). This file holds state. Candidates for moving state out of the context
    file are listed in §8; none has been moved.

## 2. Files on disk

| Path (relative to the project root) | Written by | Purpose |
|---|---|---|
| `.paper-writing/status.json` | `status.py` only | The current snapshot. Always valid against the schema. |
| `.paper-writing/status.log.jsonl` | `status.py` only | One JSON object per write: time, actor, command, arguments, and the unit after the write. The snapshot can be rebuilt from it. |
| `status.schema.json` (in the plugin) | this repository | The schema `status.py` validates against. |

Both project files are committed with the paper. The log is what makes "we never lose track of
what has been done" hold after a bad write: the snapshot is rebuildable.

## 3. Record shapes

### `layout`

| Key | Required | Meaning |
|---|---|---|
| `paper` | yes | Folder holding the LaTeX source (often `paper/`) |
| `sections` | yes | Glob for the section files, e.g. `paper/sections/*.tex` (upstream's greps assume a `sections/` layout, `USAGE.md:9`) |
| `main` | | The root `.tex` |
| `data` | | Folder with the paper's data and analysis scripts |
| `sources` | | Folder with saved sources (PDFs, page copies) |
| `build` | | Folder the build writes into |
| `build_script` | | Script or make target that builds the PDF and the review copy |
| `pdf` | | The compiled PDF |
| `review_copy` | | The Markdown copy reviewers read (`review.py --review-copy`) |
| `project_context` | | The project context file |
| `notes` | | Folder for session logs and reports |

### `unit`

| Field | Meaning | Set by |
|---|---|---|
| `status` | `not_started`, `in_progress`, `done`, `superseded`, `skipped`. Absent on a pure container, whose status is derived from its children (§5). | `status.py` from the verb used |
| `type` | A token the router reads. Sections: `intro`, `evaluation`, `design`, `background`, `related_work`, `abstract`, `conclusion`, `other`. Figures: `data`, `nondata`. | `init` guesses it from the file name; `set` corrects it |
| `file` | The unit's primary artifact: a section's `.tex`, a figure's spec or rendered file, a stage's report | `init` or `set` |
| `sessions` | Every work session on this unit, in time order; the last is current | `start`, `finish`, `skip`, `supersede` |
| `reviews` | Independent reviews of this unit | `review record` only |
| `steps` | Child units, keyed by id | any verb addressing a child path |

Status meanings: `done` means the last session finished with evidence. `superseded` means done and
then invalidated by later work, typically a structural rewrite (`ORIGINAL-INTENT.md` §3, Stage 3
"structural-rewrite trigger"; upstream `editorial_principles.md:57-65`); it is never set
automatically. `skipped` means deliberately not performed for this paper.

### `session`

| Field | Meaning |
|---|---|
| `started` | Clock time when `start` ran |
| `finished` | Clock time when `finish`, `skip` or `supersede` ran; absent while open |
| `by` | `human`, `agent`, or `script:<name>` |
| `evidence` | Files that show the work. Required (at least one) to finish a unit that has no `file`; for a unit with a `file`, the file must exist and be non-empty and is added to the evidence |

### `review`

| Field | Meaning |
|---|---|
| `at`, `by` | Clock time; `script:review.py` |
| `agent` | Reviewer agent name (`reviewer-writing`, `reviewer-facts`, a project's own) |
| `report` | The report file |
| `source_sha256` | Computed by `status.py` over the unit's `file` (a section) or over all section files concatenated in file order (`closure`); never supplied by the caller |
| `critical`, `major`, `minor` | Parsed by `review.py` from the reviewer's report (§7.3); the drafting agent never supplies them |

## 4. The conventional tree

Ids below are conventions the router and the mode files agree on. A unit that is absent is
treated as `not_started`. Adding or renaming an id changes this table, not the schema.

```
units
├─ context                 Stage 1: produce project_context.md        file: project_context.md
│   ├─ story               A. Story mode (ORIGINAL-INTENT §3 A)        steps 1 … 10
│   ├─ brainstorm          Stage 1 brainstorming                       steps p1 … p6, gitignored
│   └─ from_draft          "build the context from my draft" (no upstream procedure, §6.1)
│       (exactly one of the three is taken; the others are skipped)
├─ architecture            Stage 2                                     steps section_table, figure_plan
├─ sections                container; one child per section, file = its .tex
│   └─ <id>  type:<kind>   steps: draft0 (intro only), scaffold, draft, checklist, citations, rewrite
│                          reviews: from review.py
├─ figures                 container; one child per planned figure
│   └─ <id>  type:data|nondata   steps (nondata only): spec, generate, critique
├─ integration             Stage 4
├─ compression             Stage 5 (skipped when the paper is under budget without it)
├─ closure                 whole-paper closure reviews (S31)          reviews: from review.py
├─ submit_check            pre-submission checks
└─ respond                 mode V, only when reviews arrive
```

Per-section step ids and their tree nodes:

| Step | Node in `ORIGINAL-INTENT.md` §3 | What finishes it |
|---|---|---|
| `draft0` | Stage 3, Draft 0 Intro (intro only) | the framing introduction written; evidence: session log |
| `scaffold` | Stage 3 per-section step 3 | labels or topic sentences in the `.tex` |
| `draft` | Stage 3 per-section step 4 | the first full draft |
| `checklist` | Stage 3 per-section step 6 | the section's `writing_checklists/` run; evidence: notes file |
| `citations` | Stage 3 per-section step 7 (P14) | the citation carry-forward scan; evidence: notes file |
| `rewrite` | Stage 3, Final Intro, or any section after a structural rewrite | the from-scratch rewrite |

The edit gate's grep and line-read (Stage 3 steps 5a and 5b) are not recorded per edit; they are
too frequent, and the next review supersedes their outcome. The independent review (5c) is a
`review` on the section.

## 5. Derived facts (never stored)

| Fact | Rule |
|---|---|
| status of a unit without `status` | `done` if every child is `done` or `skipped`; `in_progress` if any child has a session; else `not_started` |
| file present | `file` resolves under the project root, exists and is non-empty |
| entry path | the child of `context` that is `in_progress` or `done` |
| context ready | `context.file` present and `context` derived `done` |
| section order | sort of the section units by `file` |
| section drafted | `draft` is `done` or `rewrite` is `done` (a `superseded` draft is not done) |
| intro has Draft 0 | `sections/intro/draft0` is `done` |
| intro finalised | `sections/intro/rewrite` is `done` |
| current hash | SHA-256 of the unit's `file` now (closure: all section files concatenated in section order) |
| review current | `review.source_sha256` equals the current hash |
| reviewed clean | for every reviewer agent the project runs (the plugin's `agents/` plus `.paper-writing/agents/`), the latest review by that agent is current with `critical == 0` and `major == 0` |
| closure clean | `closure` reviewed clean, with the closure hash |
| figure ready | `figures/<id>/generate` is `done` |

Why "reviewed clean" needs a current hash: upstream's own closure rule is that CLEAN requires the
reviewer's sign-off, not the author's (`gate_semantic.md:203-208`), and a later edit silently voids
that sign-off. Hashing makes the voiding visible without anyone remembering to update a status.

## 6. Routing: from facts to the next mode

The router is `status.py next`. It returns one `next` action, a `pending` list of side tasks, and
`blocked` notes. A mode named by the user always wins; the router is the default when none was
named (this fork's `SKILL.md`: "If the user gave no mode ask them, or select it yourself if it's
obvious from their request or from the project status").

Rules are evaluated in order; the first match is `next`. Mode names are this fork's (`SKILL.md`,
Modes table). The order follows `ORIGINAL-INTENT.md` §3 with Draft 0 before Architecture (its
§6.2). "Not done" below means neither `done` nor `skipped`.

| # | Condition | `next` |
|---|---|---|
| 1 | no `status.json` | `status.py init`, then re-evaluate |
| 2 | no entry path and context file absent | ask: `story` or `brainstorm`; nothing injected |
| 3 | entry path is `story`, not done | `story <first of steps 1 … 10 not done>` |
| 4 | entry path is `brainstorm` or `from_draft`, not done | `brainstorm <first of p1 … p6 not done>`, then `brainstorm` until `context` is done |
| 5 | intro has no Draft 0 | `draft intro` (Draft 0) |
| 6 | `architecture` not done | `architecture` |
| 7 | first section in the order `evaluation`, `design`, `background`, `related_work`, then any other type by file order, that is not skipped and not drafted | `draft <id>`, or `rewrite <id>` when its `draft` is `superseded`. `design` is reported `blocked` while a `nondata` figure under `figures` with its `file` in the design section is not ready (upstream `figure_synthesis_guide.md:309`) |
| 8 | intro not finalised | `rewrite intro` |
| 9 | `abstract` present, not skipped, not drafted | `draft abstract` |
| 10 | any drafted section not reviewed clean | review of that section (today `loop <id>`; the plugin may give the review step its own mode) |
| 11 | `integration` not done | `integrate` |
| 12 | `compression` not done | `compress` |
| 13 | closure not clean | `loop all` |
| 14 | `submit_check` not done | `submit-check` |
| 15 | all of the above satisfied | report complete; `respond` is never routed, only requested |

`pending` always lists, whatever `next` is: `nondata` figures whose `spec`, `generate` or
`critique` is the first not done (`figure spec|generate|critique <id>`); drafted sections whose
latest review is stale (hash changed); units with an open session older than the current day.

Two routing choices here are choices, not upstream facts, recorded so they can be revisited:
Draft 0 before Architecture (rule 5 before 6; `ORIGINAL-INTENT.md` §6.2 gives the evidence both
ways), and a stale review being `pending` rather than `next` (so finishing drafts is not
interrupted by re-reviewing every edit).

## 7. Script contract: `status.py`

Not implemented. This is the interface a future implementation must satisfy, so that `review.py`,
the plugin's loader and the mode files can be written against it now.

### 7.1 General behaviour

- `--project DIR` names the project root (default: the current directory, as `review.py` does).
- A unit is addressed by its path of ids: `sections/evaluation/draft`, `context/brainstorm/p3`,
  `figures/arch/critique`, `compression`.
- Every write: apply the change, validate the whole file against `status.schema.json`, refuse and
  change nothing on failure, write atomically, append one event to `status.log.jsonl`, set
  `updated`.
- Timestamps come from the clock. No command accepts a time.
- Evidence paths are checked to exist and be non-empty. Nothing else about them is checked.
- `--by` is required on every write: `human`, `agent`, or `script:<name>`.
- Exit codes: `0` done; `1` refused, reason on stderr (missing evidence, open session, invalid
  transition, schema failure); `2` usage error.

### 7.2 Commands

| Command | Effect | Refuses when |
|---|---|---|
| `init --paper DIR --sections GLOB [--main F] [--data DIR] [--sources DIR] [--build DIR] [--build-script F] [--pdf F] [--review-copy F] [--project-context F] [--notes DIR]` | Writes `layout`; creates the conventional tree of §4 with every unit `not_started`; one section unit per glob match with `file` set and `type` guessed from the file name as `mode_files.sh` does | `status.json` exists |
| `set <path> [--file F] [--type T]` | Creates or corrects a unit, creating missing parents | `F` does not exist |
| `start <path> --by A` | Opens a session; status becomes `in_progress`. On a `done` unit this reopens it (more work on it) and the history stays in `sessions` | an open session exists |
| `finish <path> --by A [--evidence F …]` | Closes the open session; status becomes `done`. A unit with a `file` needs that file present; a unit without one needs at least one evidence path | no open session; evidence missing or empty |
| `skip <path> --by A` | Status becomes `skipped`; closes any open session with a zero-length session recording who and when | the unit is `done` |
| `supersede <path> --by A --evidence F …` | Status becomes `superseded`; closes any open session | the unit is not `done` |
| `review record --unit <path>\|closure --agent A --report F --critical N --major N [--minor N] --by script:<name>` | Appends a review; computes `source_sha256` itself | report missing or empty; unit has no `file` (except `closure`) |
| `next [--format json\|text\|mode]` | The router (§6). `mode` prints the mode and step words for the loader | read-only |
| `show` | Human-readable tree of the snapshot with the derived facts | read-only |
| `check` | Validates the file, recomputes derived facts, lists inconsistencies: a `file` that is missing, a stale review, a `done` parent with an `in_progress` child, a unit id outside the conventions of §4 | read-only |
| `rebuild` | Rebuilds `status.json` from the log | log missing |

### 7.3 What `review.py` must do

After writing a report, `review.py` calls `review record` with the counts. For that it needs counts
it can trust, which means the reviewer agents' reports need one machine-readable verdict line in a
fixed form (for example a final line `VERDICT critical=0 major=2 minor=5`), produced by the
reviewer, parsed by `review.py`, never typed by the drafting agent. The exact line is for
`review.py` and the agent definitions in `agents/` to settle; this spec only requires that the
counts reach `status.py` from the reviewer's own output.

### 7.4 What the loader does

At skill or plugin start, when the user named no mode: run `status.py next --format mode` and pass
its output to the mode-file resolver (today `mode_files.sh "$CLAUDE_PLUGIN_DATA"
"$CLAUDE_PROJECT_DIR" <mode> <step>`). When `next` returns rule 2's "ask", inject nothing and let
the agent ask. When the user named a mode, ignore the router. Whether this runs from the skill's
`!` line or from a `SessionStart` hook is the plugin's choice; the contract is only the command and
its output.

### 7.5 What an agent is told

An agent never opens `status.json`. Each mode file names the unit path it works on and tells the
agent to run `start` when it begins and `finish` with the evidence when it ends: a drafting mode
works on `sections/<id>/draft` and finishes with its session log; brainstorming finishes
`context/brainstorm/p<N>` after each phase and `context/brainstorm` after the context file is
written; and so on per §4. A refused command (exit 1) means the evidence is missing, and the
agent's job is to produce it, not to argue with the script.

## 8. Candidates for moving out of `project_context.md`

Upstream's `project_context.md` template mixes content with state. The state-like parts could live
here instead; none has been moved, and moving any of them is a separate decision.

| In `project_context.md` (upstream `examples/project_context.md`) | State or content | Could become |
|---|---|---|
| per-claim `Status: STRONG / NEEDS WORK / MISSING` (`:35`, `:41`) | state | a `claims` container with one unit per claim, if claims get ids |
| `Timeline` table with milestones and statuses (`:112-118`; example `:106-113`) | state | generated from unit statuses, not kept |
| `Key Figures Needed`, data / non-data classification (`:84-110`) | mixed | `figures/<id>.type`; the "shows" and "claim supported" text stays in the context file |
| upstream's audit ledger `notes/AUDIT_LEDGER.md` (`loop_mode.md:14-24`) | state | replaced by `reviews` on sections and `closure` plus the derived "reviewed clean" |

## 9. Open questions

- Whether the plugin wants a separate mode name for "review this section" (rule 10) or keeps
  routing it through `loop`.
- Whether `status.py` should itself add `project_context.md` to `.gitignore` when
  `context/brainstorm/gitignored` is finished (upstream `SKILL.md:186`), or only record that
  someone did.
- Granularity below the section (per paragraph or per edit) is deliberately not modelled; if the
  edit gate's grep results ever need recording, that is a new record shape and a schema bump.
