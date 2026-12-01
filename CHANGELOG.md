# Changelog

All notable changes to the paper-writing skill.

## [Unreleased] — 2026-12-01 — The facts reviewer's text greps run on the review copy

- `scripts/review.py`: the facts reviewer's text greps (no `target`) run on the section in the
  review copy, as the writing reviewer's do, with hits as `<line>: …`; the `.tex` is no longer read
  for them (the macro cache, `\section` matching and source-mapped hits are gone from `review.py`;
  the post-edit hook still reads the `.tex` that way). The main `.tex` (`--tex-main`, or the one the
  macro cache was built from) is now used only to find the `.bib` files for `target: bib` greps.
- `rules/SCHEMA.md`: documents the `grep` entry's fields, and `target` (none, `bib`,
  `compile-log`): what each runs on and which script runs it. `CLAUDE.md`: says so.
- `scripts/prebuild.sh` and `scripts/postbuild.sh`: a paper's build script calls the first before
  it builds and the second after, with `--main`, `--build-dir`, `--pdf` and `--lualatex`, so the
  plugin's build steps change without changing each paper's build. The post-build writes the
  macro cache (`tex_cache.py`); the pre-build does nothing yet. `USAGE.md` says to call them.
- `hooks/bash-guard/allowlist.json`: `lualatex` is on the read-only list (blocked with
  `-shell-escape` or `--enable-write18`), so `scripts/tex_cache.py`'s probe build, which runs it in
  the paper's source folder, is no longer blocked. Two tests that used `lualatex` as an unlisted
  program use `latexmk`; three new tests cover `lualatex`.

## [Unreleased] — 2026-11-30 — Reviewers are never handed a grep to run

- `scripts/review.py`: the "Grep aid" block (`grep_aid`, a bash block of the greps the script did
  not run itself, for the reviewer to run) is removed. Before a review starts, every grep of every
  rule asked of the reviewer is checked to have text to run on; if one has none, the review does
  not start and the author is told which rules and why (for the facts reviewer: no main `.tex`
  known, i.e. no macro cache and no `--tex-main`; no `.bib` named; no `\section` matching the
  heading). With `--tex-main` and no cache, the facts reviewer's greps run with every macro read as
  "?", and a note says so. The writing reviewer's questions are unchanged.
- `rules/SCHEMA.md`: says so.

## [Unreleased] — 2026-11-30 — The facts reviewer's greps run in review.py

- `scripts/review.py` runs the facts reviewer's greps itself, as it does the writing reviewer's:
  text greps on the section's `.tex` files read as they print (`tex_source.py` with the macro
  cache; the section is found by its `\section` title, from its `\section` to the next), each hit
  shown in the source as `<file>:<line>: …`; `target: bib` greps (S32's) on the `.bib` files the
  paper's `\bibliography` names. Its questions no longer carry a "Grep aid" block to run, except
  for a grep with nothing to run on (no main `.tex` known: `--tex-main`, default the one the cache
  was built from). The writing reviewer's questions are unchanged.
- `scripts/tex_source.py`: `CACHE` and `load_cache`, shared by `review.py` and the hook.
- `rules/SCHEMA.md`, `CLAUDE.md`: say which text each reviewer's greps run on.

## [Unreleased] — 2026-11-30 — Mechanical greps after every .tex edit, on the text a reader sees

- `hooks/mechanical_check.py` (PostToolUse, Write|Edit|MultiEdit; registered in `hooks/hooks.json`):
  in /paper-writing sessions, after each edit of a `.tex` file in the project, runs the text greps
  of every rule with an `author` block (skill and project rules, loaded as `review.py` loads them)
  on the lines the edit changed (the whole file for Write) and returns the hits as context for the
  agent: `ID: title`, the grep's hint, then `- <line>: <the .tex line, the match in **bold**>`, or
  a line saying the checks pass. It never blocks an edit. Rules limited to section kinds are left
  out until something declares a file's kind (`section_kind`).
- `scripts/tex_source.py`: parses a `.tex` file with pylatexenc and renders it as the text a reader
  sees, every character mapped back to its source span, so the greps run on prose and each hit is
  shown on the `.tex` line. A macro call reads as its macro's template, else as the text the last
  probe build saw it print, else as `?`.
- `scripts/tex_cache.py` and `scripts/texprobe/` (`pwprobe.sty`, `pwprobe.lua`): one extra LuaLaTeX
  run after the paper's build, reusing its `.aux` and `.bbl`, records what every macro call printed
  and writes `<build dir>/tex-printed.json`. The paper's files are not changed: markers are inserted
  into the lines as TeX reads them, a LuaTeX attribute carries each call's id, and the text is read
  from each shipped page. `--compare-pdf` checks that the probe build's text equals the paper's PDF.
  It starts from the macros the last cache had to leave unwrapped, so a build normally costs one
  LuaLaTeX run (`--fresh` tries them all again). LuaLaTeX only.
- `README.md`, `USAGE.md`, `CLAUDE.md`: the install line adds `pylatexenc`.
- The author no longer runs the text greps by hand: `gate_mechanical.md` loses Part C (the
  generated bash block, `@@grep-script`) and its "report the grep counts" lines and says the
  greps run after every edit; `rules/SK6` (items 0 and 6, Process step a), `rules/SK3`,
  `loop_mode.md` (step 3a, the ledger's grep counts), `review_process.md` ("Before a pass" step 1,
  the ledger line) and `rules/SCHEMA.md`'s `grep` comment say the same. `USAGE.md` drops the
  `sections/*.tex` layout note and says how the cache is made. The artifact gate's compile-log
  greps (A1–A4) are unchanged: the hook does not read the log. `expand_includes.py` still renders
  `@@grep-script`; no file uses it now.

## [Unreleased] — 2026-11-30 — Rule patterns compiled with the regex package

- `scripts/review.py` (the writing reviewer's auto-grep) and `scripts/check_rules.py` compile rule
  patterns with the `regex` package instead of `re`. `regex` accepts POSIX classes such as
  `[[:alnum:]]`, which `re` reads as a literal set (it warns "Possible nested set" and matches
  nothing intended), so patterns written for grep can be used as written. Its default mode is
  compatible with `re`; the current patterns use no syntax the two read differently, and
  `check_rules.py` and `review.py --dry-run` give the same output with either.
- `README.md`, `USAGE.md`, `CLAUDE.md`: the install line adds `regex` to `pyyaml`.

## [Unreleased] — 2026-11-29 — Red-team protocol removed; reference fixes from the fork audit

- `red_team_protocol.md`, `rules/RT1-reviewer-instructions.md`, `rules/SK19-independent-review-step.md`
  and the parked `modes/run-review.md` are removed: `review_process.md` is the review process.
  References in `README.md`, `DESIGN.md`, `loop_mode.md`, `review_process.md`, `modes/reviewer.md`
  and `rules/SK3` now point at `review_process.md`; `loop_mode.md` steps 3d and 4 defer to it instead
  of "spawn a fresh subagent" and "fix every finding".
- `modes/draft.md`: one line after the audit says to run the independent review as
  `review_process.md` describes (no loaded file said when to run it).
- `rules/S9`: the writing reviewer's block loses the term-map item, which was an author instruction
  and named a file the reviewer is not sent; the two checks a reader can make remain.
- `rules/S20`: no longer scoped to abstract, intro and conclusion; its second sentence applies to
  every section.
- `scripts/review.py`: the auto-grep skips Markdown table separator rows and the `!` of image
  syntax, which produced false M1 and M15 hits on every table and figure.
- M2, M3, M5, M11, M12, M16, M17, M18, M19: the author's block starts with the rule's number, as the
  reviewer's does, so a fix can be recorded by ID.
- M1: exception added, an en-dash between two numbers is a range, not a dash (the review copy renders
  `--` ranges as `–`), and the Unicode grep no longer matches an en-dash with a digit on both sides.
- `agents/reviewer-writing.md`: one sentence says the project's instructions name where the rendered
  pages are and to use them for layout and float questions (A5–A9).
- `craft_reference.md`, base register: "Interpret figures, don't just cite", from the removed quick
  reference, which had been its only home for the author.

## [Unreleased] — 2026-11-29 — The skill is a Claude Code plugin

- `.claude-plugin/plugin.json` and `marketplace.json`: the repo is a plugin and its own marketplace.
  The plugin supplies the skill, the agents (`paper-writing:<name>`; `--agent <name>` still finds
  them) and the hooks.
- `hooks/hooks.json`: the paper_guard and bash-guard hooks `setup` used to write into
  `~/.claude/settings.json`, same commands. SKILL.md's frontmatter hooks name `${CLAUDE_PLUGIN_ROOT}`
  instead of paths `setup` filled in.
- Include lines are expanded when the skill loads, not at install: `scripts/expanded_view.py`
  (run by `mode_files.sh`) writes an expanded copy into the plugin's data folder, replaced whole
  when a source file changes; `mode_files.sh` lists the mode files from it and says where it is. SKILL.md's
  `@review_process.md` line became a `!` line. `expand_includes.py` parses each rule file once per
  run, with libyaml when available (the whole tree: 0.7 s, down from several seconds).
- `mode_files.sh` creates a default `.paper-writing/bash-guard.json` (`paper/`, `paper-data/`)
  in a project that has none.
- `setup` is gone: install with `claude plugin install paper-writing --marketplace <clone>`. The
  `[paper-writing]` auto-mode `soft_deny` rule it wrote is dropped; bash-guard covers those writes.

## [Unreleased] — 2026-11-17 — Reviewers report problems; the author decides the fix

- `gate_semantic.md` (header) and `red_team_protocol.md`: a reviewer's finding gives the line and
  why it matters to a reader, no longer a concrete fix; the author decides the fix.
- `gate_mechanical.md` Part C: the greps name no files; whoever runs the script (author or
  independent reviewer) runs them against the paper.
- `gate_semantic.md`: S15 also asks for a citation or cross-reference on every technical claim
  (Principle 14), and that the cited source says what the claim says, counts included; S4 also flags a section ordered the way the author worked rather than the way
  the reader needs (Intervention Type 2). Both reach the independent reviewer this way.
- S33 and its copies: detail the reader does not need moves to the cut file, not the companion
  artifact.

## [Unreleased] — 2026-11-17 — S33: validation detail belongs in the companion artifact

- Added **S33** to `gate_semantic.md` (Group 5): validation detail the reader does not need to trust
  the result moves to the companion artifact; the article keeps one sentence that cites it. Same
  test in `compression_patterns.md` Pattern 4 (author side) and `red_team_protocol.md` (triage of
  "add more detail" findings). S29 lens (d) carries S33.
- `project_context.md` template gains a **Companion artifact** field.
- Cross-references to the semantic gate say "every S-numbered item" instead of a numeric range,
  which had drifted twice (S32 missing from two files, S33 from all).

## [Unreleased] — 2026-10-10 — Venue examples become a drafting gate

- Principle 10 ("read 3–5 recent accepted papers at the target venue") now appears in the ordered
  steps: a Stage 3 gate (once per writing session, before any draft) and step 4 of "Help me write
  section X". It previously lived only in `editorial_principles.md`, so an agent following the
  checklists step by step skipped it and drafted from rules alone.

## [v3.2.0] — 2026-11-04 — Story mode, usage guide, synthetic examples

### Added
- **Story mode** (`story_mode.md`): ten steps (plus a short path for workshop papers and short deadlines) from an existing record (meeting notes, drafts, code, reviews, related work) to a paper story, a Draft 0 introduction and outline, a calibration spec, and a filled `project_context.md` that hands off to Stage 2. Each step has a request template, a done-when test and the usual failure with its corrective request; includes intro structures by venue and a failure-mode table.
- **`USAGE.md`**: a student-facing guide covering setup, the first session, a situation-to-mode table, outputs, iteration, other skills, customizing, privacy and troubleshooting.
- **Private overlays**: the skill reads a private overlay skill when one is installed, so a group can keep real cases and project records out of this public repository.

### Changed
- Every example is now synthetic. The filled-in project context is a fictional system (`examples/example_project_context.md`); example sentences, headings, captions and numbers across the rules and guides were rewritten to teach the same lessons without referring to real projects.
- The skill description names the defaults as the SNL lab's house style (customizable) and no longer lists specific papers as triggers.
- `setup` installs `story_mode.md`.

## [v3.1.0] — 2026-07-31 — S32: citation authenticity and bibliographic accuracy

- Added **S32** to `gate_semantic.md` (Group 4 — Rigor and grounding, numbered out of sequence to
  avoid renumbering S19–S31): every `.bib` entry must be verified against a real, authoritative
  source (RFC Editor, Crossref, dblp, Semantic Scholar) — not from model memory — for existence,
  complete and correctly-ordered author list, exact title, and correct venue/year. Closes a real gap:
  Principle 14 (`editorial_principles.md`) required every claim to *have* a citation but nothing
  checked that a citation was *real*. First applied against a 32-entry chapter bibliography outside
  this repo: 28 clean, 4 real discrepancies found (a one-year-off date, two real papers' metadata
  conflated under one entry, an RFC cited under the wrong number, an 11-author truncation on a
  21-author paper) — zero outright hallucinations, but each would have misled a reader tracing the
  source. Updated the `S1–S31` range references in `README.md`, `CLAUDE.md`, and `loop_mode.md` to
  `S1–S31, S32`.

## [v3.1.0] — 2026-07-23 — Artifact gate: render and inspect the PDF

### Added
- **`author_profile/gate_artifact.md`** — a fourth gate that audits the rendered PDF, not only the
  source. **Part A** greps the compile log (`Overfull \hbox/\vbox`, undefined refs/citations,
  missing assets/colors). **Part B** renders every changed page and inspects each float for
  clipping/overflow, reused-float template-refit, legibility + axis units, color-as-only-channel,
  caption terseness (G7), and placement/reference-locality.
- Wired into the **Mandatory Style Audit** as scan item 8 and process step (d): any edit that adds
  or changes a float, caption, or table must compile → grep the log → render → inspect before it is
  reported done, and the independent red-team is handed the **rendered page images**, not only the
  `.tex`.

### Why
- The style audit was **source-only**, so figures and tables shipped unexamined. A `figure*` reused
  from another venue's template overflowed the column and clipped its content while the text gate
  reported the section clean; result tables encoded "kept vs lost" by color alone. Rendering the
  page and looking at it is the check that catches these. "Audited" now requires a render, not a
  mental pass.

## [v3.0.1] — 2026-07-20 — Fix-level provenance in the audit ledger

- The independent red-team's findings and the `/loop` audit ledger now **require citing the exact
  rule ID** (`M#` from `gate_mechanical.md`, `S#` from `gate_semantic.md`) for every fix — e.g.
  `§3.2: fixed 2× M11 passive, 1× M12 wordiness`. This restores full fix-level traceability (which
  rule each iteration addressed) that had been implicit after the v3.0.0 consolidation. Provenance
  keys to the self-contained gate IDs; no external-source citation is reintroduced.

## [v3.0.0] — 2026-07-20 — Style-enforcement pipeline + three-gate architecture

The skill moves from a style *reference* to an evidence-gated *enforcement pipeline*, and the style
layer is consolidated from seven overlapping files into three clean gates.

### Added
- **Mandatory style audit** on every tex edit — not user-triggered, applies to every paragraph-level change.
- **Independent, evidence-gated red-team** (`red_team_protocol.md`): a reviewer that did *not* write
  the text re-runs the greps and applies the semantic gate with a fresh-reader lens, returning
  findings rather than self-certifying "audited."
- **`/loop` mode** (`loop_mode.md`): a resumable, disk-backed audit → red-team → fix cycle that
  processes one section per iteration and stops itself when every section is clean.
- **Three-gate style architecture:**
  - `author_profile/gate_mechanical.md` — the single greppable gate (M1–M18): em-dashes, antithesis,
    filler/pompous/fancy words, passive voice, wordiness, term-drift — one grep script.
  - `author_profile/gate_semantic.md` — the single reader-judgment gate (S1–S31): define-before-use,
    followability, coherence, consistency, rigor/grounding, honest positioning, figures, closure gate.
  - `author_profile/craft_reference.md` — the positive "how to write" layer, in three registers
    (base/terse, conceptual/position, warm/narrative).
- **Zero-tolerance active voice**, enforced in the base gate — no exceptions, including methods and
  evaluation.
- **`DESIGN.md`** — the rationale and evidence behind each rule.

### Changed
- **Consolidated 7 style files into 3** (1,395 → 578 lines, 59% smaller) and resolved an internal
  contradiction where one file relaxed rules another hard-banned.
- **De-named throughout** — registers are described by what they do, not modeled on any named
  researcher's voice; sources are credited factually in `DESIGN.md`, not framed as authorities to
  imitate.
- **Lean README** (332 → ~150 lines); the rationale essay moved to `DESIGN.md`.
- Capability preservation for the consolidation was verified by an independent code-model red-team
  (two passes, closure clean).

### Removed
- **BREAKING:** `author_profile/de_ai_checklist.md`, `accessibility_checklist.md`,
  `hardening_checklist.md`, `elements_of_style_checklist.md`, `voice_profile.md`,
  `shenker_voice_profile.md`, `kurose_voice_profile.md` are removed, replaced by
  `gate_mechanical.md`, `gate_semantic.md`, and `craft_reference.md`. Forks that reference the old
  filenames must update their pointers.

## [v2.0] — Figure synthesis

- Three-mode figure-synthesis workflow (spec → generate → critique) for non-data figures.
- Seven figure archetypes; hybrid AI-image-prompt / TikZ generation; venue-specific styling.
- Active-voice rule tightened (no passive for methodology).

## [v1.0.0] — Writing pipeline

- Five-stage pipeline, 14 editorial principles, brainstorming workflow, rhetorical move sequences,
  section checklists, compression patterns.
