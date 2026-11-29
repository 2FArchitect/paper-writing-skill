# Original author's intent: the upstream paper-writing skill

**Status of this document.** This is a best-effort reconstruction of what the upstream author
(Arpit Gupta, SNL lab, UC Santa Barbara) intended the paper-writing process to be, assembled by
reading every file of the upstream repository at the commit this fork was taken from. It is a
reference for understanding the original design, not a rulebook. Where the upstream files are
clear, this document reports what they say and where. Where they are unclear or contradict each
other, it records the contradiction, the evidence, and one reading of the intent, marked as a
reading. Nothing here is a decision about what this fork should do.

Every factual statement carries a reference of the form `file:line` into the upstream commit, so
that a future reader can verify it. Statements marked **Reading:** are interpretations and say
what evidence they rest on.

## 1. The source and how to verify a reference

- **Upstream commit used as "the original":** `7580982` in this fork's own history (merge commit
  "Merge pull request #4 from SNL-UCSB/story-mode-usage-sanitize", Arpit Gupta, 2026-11-04). It
  is the last commit on upstream `main` before the first commit by this fork's owner
  (`git log --format='%h %an %s' | sed -n '1,/Arpit Gupta/p'` in this repository shows the
  boundary). Its content is upstream release v3.2.0 (`CHANGELOG.md:5` at that commit).
- **Verify any `file:line` reference:** `git show 7580982:<file> | sed -n '<line>p'`, or export
  the whole tree: `git archive 7580982 | tar -x -C <empty dir>`.
- **A later upstream commit on a branch:** `2b5f0f5` (Arpit Gupta, 2026-11-05, "Story mode:
  required ledger, derivation, exemplar table; story-document review rules") sits on
  `origin/story-mode-usage-sanitize`, one commit past `f9483fd`, and is not an ancestor of
  `7580982`. It changes only `story_mode.md`, `CHANGELOG.md`, two checklists and one grep in
  `gate_mechanical.md` (`git diff --stat 7580982 2b5f0f5`). Items from it are marked `[branch]`
  below because they show the author's latest intent for story mode even though they were never
  on upstream `main` as far as this fork can see.
- **Two more upstream branches that never reached upstream `main`:**
  `origin/add-citation-verification-gate` (commit `c4c3d1d`, 2026-07-31, adds S32 "Citation
  authenticity and bibliographic accuracy", CRITICAL, to `gate_semantic.md`) and
  `origin/add-artifact-gate` (commit `af93d96`, 2026-07-23, "render and inspect the PDF, not
  just the source"). `git merge-base --is-ancestor <commit> 7580982` fails for both. The fork
  point therefore contains no citation checking of any kind.
- **The upstream repository is no longer reachable.** On 2026-11-29 both an anonymous clone and
  an authenticated `gh repo view SNL-UCSB/paper-writing-skill` returned "not found". GitHub
  records this fork's parent as `ysm827/paper-writing-skill`, which is a mirror stuck at
  upstream v3.0.1 (its newest commit is `676f852`, 2026-07-20). This fork's history is the only
  copy of upstream v3.2.0 and the three branch commits known to exist.

## 2. Upstream release history (why the files read as layers)

The upstream `CHANGELOG.md` at `7580982` gives the accretion order. It matters because several
contradictions below are explained by a later layer being added without revising an earlier one.

| Release | Date | What it added (CHANGELOG.md lines) |
|---|---|---|
| v1.0.0 | (initial, 2026-03-24 per `git log`) | Five-stage pipeline, 14 principles, brainstorming, rhetorical moves, section checklists, compression patterns (`CHANGELOG.md:71-74`) |
| v2.0 | | Figure synthesis spec → generate → critique; active-voice rule tightened (`CHANGELOG.md:65-69`) |
| v3.0.0 | 2026-07-20 | Mandatory per-edit style audit, independent red-team, `/loop` mode, the three style files `gate_mechanical.md` / `gate_semantic.md` / `craft_reference.md` replacing seven older files, `DESIGN.md` (`CHANGELOG.md:25-63`) |
| v3.0.1 | 2026-07-20 | Rule-ID citation (`M#`/`S#`) required in red-team findings and the loop ledger (`CHANGELOG.md:18-23`) |
| v3.2.0 | 2026-11-04 | Story mode, `USAGE.md`, private overlay skills, all examples made synthetic (`CHANGELOG.md:5-16`) |

## 3. The process as a tree

Line references are to the `7580982` tree. "P6" means Principle 6 in
`author_profile/editorial_principles.md`; "M11" and "S31" are rule IDs in `gate_mechanical.md`
and `gate_semantic.md`.

```
PAPER-WRITING SKILL (upstream v3.2.0) — the process the files describe
│
├─ 0. EVERY SESSION — startup                                      SKILL.md:37-46
│   ├─ read SKILL.md, then ALL of author_profile/ ("source of truth")
│   ├─ ask which paper the user is working on
│   ├─ look for project_context.md in the paper dir
│   │   ├─ found → read it, treat as binding constraints
│   │   └─ missing → choose an entry path (SKILL.md:44)
│   │       ├─ ideas live in notes/drafts/code/reviews → STORY MODE (A)
│   │       ├─ ideas live in the user's head → BRAINSTORMING (Stage 1)
│   │       └─ a draft exists → "build project_context.md from my draft;
│   │          ask only about gaps" (USAGE.md:24; no procedure, see §6.1)
│   ├─ load sibling-skill artifacts if present: survey Pass-3+ craft notes,
│   │   exploration_log.md, braindump.md, plot_context.md, WALTER narrations
│   │                                                      SKILL.md:45, 20-35
│   ├─ read a private overlay skill (*paper-writing-lab) if installed; its
│   │   project guidance takes precedence over the defaults   SKILL.md:46
│   ├─ learn the paper layout (greps assume sections/*.tex)   USAGE.md:9
│   └─ identify which pipeline stage the paper is in; enforce that stage's
│       rules                                                 SKILL.md:178
│
├─ A. STORY MODE (story_mode.md) — runs before the pipeline; ends by writing
│   │  project_context.md (story_mode.md:3, 156-163)
│   ├─ before starting: every source readable locally; commit story/ after
│   │   each step; decide who confirms framing        story_mode.md:20-24
│   │   [branch] a missing authoritative source is asked for before step 2,
│   │   never reconstructed from summaries
│   ├─ choose path                                     story_mode.md:30
│   │   ├─ FULL (conference paper, months of group work): steps 1-10
│   │   └─ SHORT (workshop / solo / deadline under a month): 1, 2, 4 (read
│   │       3-5 papers yourself, no reader agents), 5, 6, 7, 8, 9 (one
│   │       round), 10; skip 3
│   ├─ 1. read the WHOLE record → story/digest.md       story_mode.md:36-47
│   ├─ 2. connect the dots, invent nothing → story/outline.md +
│   │     "Steps beyond the record" + "Where the record differs from your
│   │     account"; done when a FRESH REVIEWER checked it   story_mode.md:49-60
│   │     [branch] + fate of every agreed element; advisor's latest statement
│   │     outranks any reviewer
│   ├─ 3. intellectual history (eras, constraints, enabling change)
│   │                                                   story_mode.md:62-73
│   ├─ 4. read closest work in depth: one shared brief, one reader agent per
│   │     family, section/line cited per cell          story_mode.md:75-86
│   ├─ 5. adjudicate novelty → ONE core contribution; every other claim gets a
│   │     verdict                                       story_mode.md:88-101
│   │     [branch] + exemplar table + "could a simpler method do it?"
│   ├─ 6. choose one framing → identity paragraph, fixed terms, what the
│   │     artifact is and is not                        story_mode.md:103-114
│   ├─ 7. Draft 0 intro + motivation OUTLINE (full prose "at the Background
│   │     stage, after the evaluation", :121) + skeleton + page map + ledger
│   │     of an earlier paper's terms + running example story_mode.md:116-132
│   │     [branch] + contribution-to-example table, Figure 1 sketch,
│   │     claims-by-evidence grid
│   ├─ 8. tie every claim to an evaluation question that could refute it
│   │                                                   story_mode.md:134-143
│   ├─ 9. converge: fresh-reviewer rounds until no critical/major; write
│   │     story/spec.md (calibration spec); recalibrate after each meeting;
│   │     before submission reviewer applies the venue's own review criteria
│   │                                                   story_mode.md:145-154
│   │     [branch] story documents: three-round cap and a lighter gate profile
│   └─ 10. hand off: fill project_context.md from the story files; Stage 2
│         refines the step-7 page map; Stage 3 starts from the step-7 intro
│         as Draft 0; MISSING placeholders allowed      story_mode.md:156-163
│
├─ STAGE 1. STRUCTURED BRAINSTORMING → project_context.md   SKILL.md:180-186
│   ├─ gate: one-sentence identity statement + contributions written as
│   │   results                                           SKILL.md:182
│   ├─ if missing: 6 phases / 34 questions, phase by phase, no skipping;
│   │   "I don't know" becomes an open question; push back on vague answers;
│   │   structural vs quantitative gap                   SKILL.md:73-79
│   │   ├─ P1 Problem Discovery Q1-7        brainstorming_guide.md:11
│   │   ├─ P2 Contribution Q8-13
│   │   ├─ P3 Evaluation Design Q14-20 ← load viz artifacts first  :60-64
│   │   ├─ P4 Positioning Q21-25 ← Q23 read last 3 accepted papers  :110
│   │   ├─ P5 Architecture & Constraints Q26-31
│   │   └─ P6 Narrative Spine Q32-34                      :145
│   │   may stop after a phase and resume later          USAGE.md:22
│   ├─ generate project_context.md from examples/project_context.md
│   │                                                     SKILL.md:79, 184
│   ├─ add project_context.md to .gitignore               SKILL.md:186
│   ├─ keep it current: update the file, do not just say it in chat
│   │                                           brainstorming_guide.md:170
│   └─ THEN write Draft 0 introduction (moves 1-5 rough, Results Preview
│       blank, disposable)      brainstorming_guide.md:174-178, SKILL.md:362
│       (placement relative to Stage 2: see §6.2)
│
├─ STAGE 2. ARCHITECTURE                                   SKILL.md:188-202
│   ├─ gate (outputs): section outline with claim assignments, per-section
│   │   narrative arcs, figure/table plan, evaluation structure, page budget
│   ├─ inputs: survey craft extractions; plot_context.md and WALTER as
│   │   figure-plan entries                               SKILL.md:192-194
│   ├─ output table Section | Pages | Key claim | Figures/Tables  SKILL.md:196
│   └─ classify every planned figure                      SKILL.md:202
│       ├─ needs experimental data → /viz (outside this skill)
│       └─ structure / flow / concept → FIGURE SYNTHESIS spec mode (F), for
│           ALL non-data figures in this stage  figure_synthesis_guide.md:303-307
│
├─ STAGE 3. SECTION DRAFTS                                 SKILL.md:204-232
│   ├─ ENFORCED ORDER: Draft 0 Intro → Evaluation → Design/Method → Background
│   │   → Related Work → Final Intro → Abstract            SKILL.md:206
│   │   └─ user asks to skip Draft 0 → explain why not    SKILL.md:214
│   ├─ FOR EACH SECTION ("Help me write section X", SKILL.md:325-332)
│   │   ├─ 1 load project_context.md; author_profile/*; the section's file in
│   │   │   section_rhetorical_moves/; craft_reference.md while drafting
│   │   │                                   SKILL.md:326-328, 90
│   │   ├─ 2 choose the register before drafting
│   │   │                                   craft_reference.md:112, 178-189
│   │   ├─ 3 scaffold: paragraph labels or % purpose comments ("each comment
│   │   │   is a contract"), topic sentences read in sequence, prose only
│   │   │   when the sequence holds         SKILL.md:216-230; P6 (:67)
│   │   ├─ 4 draft the moves; first draft comprehensive, no self-censoring
│   │   │                                   SKILL.md:363; P12 (:130)
│   │   ├─ 5 THE EDIT GATE, on every tex edit            SKILL.md:125-142
│   │   │   ├─ (a) run gate_mechanical.md Part C greps; fix every hit; paste
│   │   │   │   the counts                  SKILL.md:140; gate_mechanical.md:125
│   │   │   ├─ (b) read every changed sentence for items 0-7 (negation-first,
│   │   │   │   throat-clearing, hedging, generic adjectives, >40 words,
│   │   │   │   passive, missing carried-forward citations); report a table
│   │   │   │                               SKILL.md:131-140
│   │   │   ├─ (c) INDEPENDENT RED-TEAM     SKILL.md:140; red_team_protocol.md
│   │   │   │   ├─ fresh subagent that did not write the text; input = text +
│   │   │   │   │   gates + controlling idea; never sees the author's
│   │   │   │   │   self-assessment         red_team_protocol.md:33-37
│   │   │   │   ├─ re-runs the greps itself; applies gate_semantic S1-S31 as a
│   │   │   │   │   first-time venue reader; hunts AI-sounding / inaccessible /
│   │   │   │   │   incoherent / illogical  red_team_protocol.md:16-23
│   │   │   │   ├─ returns a findings LIST with rule ID, line, concrete fix
│   │   │   │   │                           red_team_protocol.md:24-27
│   │   │   │   └─ author fixes every finding; repeat until the reviewer
│   │   │   │       returns clean           red_team_protocol.md:37
│   │   │   ├─ (d) CLOSURE GATE: re-run after every substantive change; a
│   │   │   │   final whole-paper reviewer returns zero CRITICAL/MAJOR;
│   │   │   │   deferring items is not closure   gate_semantic.md:203-208
│   │   │   └─ only text that survived (a)+(b)+(c) with pasted evidence is
│   │   │       shown or committed          SKILL.md:140
│   │   ├─ 6 run the section's structural checklist; flag each violation
│   │   │   CRITICAL / MAJOR / MINOR before presenting  SKILL.md:148-159
│   │   ├─ 7 citation scan: restated technical claims carry \cite or \S\ref
│   │   │                                   editorial_principles.md:167-175
│   │   └─ 8 present findings and draft; the user chooses what to apply and
│   │       reads the diff                  USAGE.md:58, 11
│   ├─ SECTION-SPECIFIC
│   │   ├─ Draft 0 Intro: moves 1-5 rough, Move 6 blank, problem-first (P7),
│   │   │   disposable, never edited into the final
│   │   │       SKILL.md:210-214; introduction.md:7-11; brainstorming_guide.md:174-178
│   │   ├─ Evaluation: constrained by Draft 0; list every intro claim and map
│   │   │   to baselines/metrics/experiments first; split if two claim types
│   │   │   (P9, :98); 6 moves; Takeaway closes every cluster (evaluation.md:41);
│   │   │   write comprehensively (v2) then compress with takeaways (v3)
│   │   │                                   evaluation.md:73-97
│   │   ├─ Design: overview figure exists before drafting (generate it if
│   │   │   not); one subsection per component  figure_synthesis_guide.md:309;
│   │   │   design.md; [branch] derive the artifact from its requirements
│   │   ├─ Background: motivation written in full here, after the evaluation
│   │   │                                   story_mode.md:121
│   │   ├─ Related Work: placement decision first (post-eval = systems,
│   │   │   integrated = ML); 3 moves; under 10K chars   related_work.md:9-17, 5
│   │   ├─ Final Intro: from scratch after the evaluation; Draft 0 is
│   │   │   reference only; Move 6 filled; each claim ↔ eval subsection;
│   │   │   calibrated to how the venue reviews (S30)
│   │   │                                   SKILL.md:214; introduction.md:11, 75-83
│   │   └─ Abstract: last in the order; positives-first (S20); no file of its own
│   └─ STRUCTURAL-REWRITE TRIGGER (any time): the intro promises what the
│       evaluation does not deliver → the identity changed → rewrite from a
│       blank page rather than polish          editorial_principles.md:57-65 (P5)
│
├─ STAGE 4. INTEGRATION — whole-paper pass                 SKILL.md:234-244
│   ├─ terminology drift; claim-evidence map; key-abstraction propagation;
│   │   heading order; identity stability; flow audit; signposting; visual
│   │   balance                                           SKILL.md:237-244
│   ├─ one canonical name per concept, locked source of truth (S8, S9)
│   │                                                     gate_semantic.md:64-82
│   ├─ each number lives in one home section (S10)        gate_semantic.md:84
│   └─ figure CRITIQUE mode on all non-data figures + cross-figure consistency
│                                           figure_synthesis_guide.md:289-301, 311
│
├─ STAGE 5. COMPRESSION                                    SKILL.md:246-259
│   ├─ 7 operations IN ORDER (shortening → merging → adjectives → tutorial
│   │   deletion → claim-first → takeaways → figure/table promotion)
│   ├─ target 30-50%; report character counts before and after  SKILL.md:257
│   ├─ ratio as diagnosis: under 15% near-final; over 50% the framing changed
│   │                                       compression_patterns.md:87-96
│   └─ never pad to the page limit                        SKILL.md:259
│
├─ PRE-SUBMISSION                                          SKILL.md:261-321
│   ├─ 7 automated checks run by Claude (page count, undefined refs, embedded
│   │   fonts, figure formats, anonymization, balance package, LaTeX nits)
│   ├─ one summary table; auto-fix the mechanical; flag the rest
│   │                                                     SKILL.md:307-321
│   ├─ render the PDF and look at every figure (S28)      gate_semantic.md:183;
│   │                                                     loop_mode.md:53
│   └─ a reviewer applies the venue's published review criteria
│                                                         story_mode.md:154
│
└─ ON-DEMAND MODES
    ├─ L. LOOP MODE (loop_mode.md): ledger notes/AUDIT_LEDGER.md (:14-24);
    │   one iteration = read ledger + project_context → pick next non-CLEAN
    │   section → (a) greps (b) semantic (c) craft (d) fresh red-team → fix →
    │   re-run → update ledger with rule IDs → rebuild PDF → one-line summary
    │   (:26-42); stop when all in-scope sections CLEAN or two iterations with
    │   no progress (:44-47)
    ├─ R. "REVIEW / CRITIQUE THIS DRAFT" = advisor simulation  SKILL.md:334-338
    │   intervention types in order, numbered findings with severity +
    │   principle number + concrete rewrite        intervention_types.md
    ├─ H. HUMAN FEEDBACK CHAIN: one reader at a time, outsider → domain
    │   expert → advisor, focused asks, run mode R first  SKILL.md:346-350
    ├─ V. RESPOND TO REVIEWERS: classify framing → design → scope → rigor;
    │   acknowledge → what changed → where; never defensive  SKILL.md:352-356;
    │   after rejection re-ask what the paper claims to be (P11, :120)
    ├─ F. FIGURE SYNTHESIS (figure_synthesis_guide.md): needs
    │   project_context.md (:24); SPEC (:46-153) → GENERATE (:155-210, three
    │   prompt or compile attempts, :179, :195) → CRITIQUE five checks
    │   (:212-287) → cross-figure consistency (:289-301)
    └─ venue and register adaptation throughout     SKILL.md:117-123;
        craft_reference.md:178-189; story_mode.md:165-175
```

## 4. Reference map: where each step is described and what it produces

| Step | Primary description | Supporting files | Output the author expects |
|---|---|---|---|
| Startup | `SKILL.md:37-46` | `USAGE.md:5-26` | Loaded context; chosen entry path |
| Story mode | `story_mode.md` (whole file) | `SKILL.md:50-52, 365-366`; `USAGE.md:28-44` | `story/digest.md`, `story/outline.md`, `story/spec.md`, `project_context.md` (`story_mode.md:9-15`) |
| Stage 1 Brainstorming | `SKILL.md:56-79, 180-186` | `brainstorming_guide.md`; `examples/project_context.md`; `examples/example_project_context.md` | `project_context.md`, gitignored; then Draft 0 |
| Stage 2 Architecture | `SKILL.md:188-202` | `figure_synthesis_guide.md:303-307`; `examples/project_context.md:84-113` | Section table; `figures/figure_spec_<id>.md` per non-data figure |
| Stage 3 Drafts | `SKILL.md:204-232, 325-332` | `section_rhetorical_moves/*`; `writing_checklists/*`; `craft_reference.md`; `red_team_protocol.md`; `gate_mechanical.md`; `gate_semantic.md` | Section `.tex` files, each passed through the edit gate and its checklist |
| Edit gate | `SKILL.md:125-142` | `gate_mechanical.md:125-168`; `red_team_protocol.md`; `gate_semantic.md:192-208` | Violations table with grep counts; red-team findings list; pasted grep evidence |
| Stage 4 Integration | `SKILL.md:234-244` | `rhetorical_moves.md:68-73`; `gate_semantic.md:64-90`; `figure_synthesis_guide.md:289-301` | Cross-section fixes; figure critique reports |
| Stage 5 Compression | `SKILL.md:246-259, 340-344` | `compression_patterns.md` | Before/after character counts |
| Pre-submission | `SKILL.md:261-321` | | Summary table of seven checks |
| Loop mode | `loop_mode.md` | `SKILL.md:144`; `USAGE.md:53, 59` | `notes/AUDIT_LEDGER.md` |
| Advisor review | `SKILL.md:334-338` | `intervention_types.md`; `editorial_principles.md:177-181` | Numbered findings |
| Reviewer response | `SKILL.md:352-356` | `editorial_principles.md:120-128` | Response text |
| Figure synthesis | `figure_synthesis_guide.md` | `figure_templates/*`; `SKILL.md:368-376` | Spec, figure file, critique table |

## 5. Who the rules are addressed to

The upstream files assign each rule file to a role, but the assignment is spread across headers
and asides rather than stated in one place.

| File | Addressed to | Evidence |
|---|---|---|
| `gate_mechanical.md` | Author on every edit, AND the red-team re-runs it without trusting the author | `gate_mechanical.md:3-7` ("Run it on every .tex edit in the base gate, and again in the red-team/loop pass"); `red_team_protocol.md:17` |
| `gate_semantic.md` | The red-team and loop reviewer, as a fresh reader | `gate_semantic.md:5-6`; S29 "none by the author" (`:192-193`) |
| `craft_reference.md` | Author while drafting; "not a checklist to run" | `craft_reference.md:3-5`; `SKILL.md:90` ("Read while drafting a paragraph") |
| `writing_checklists/*` | Author, after generating a section draft | `SKILL.md:148-159` ("After generating ANY section draft, Claude MUST also read the corresponding structural checklist and run it") |
| `editorial_principles.md`, `intervention_types.md` | The on-demand advisor-simulation review (mode R) | `SKILL.md:334-338`; `editorial_principles.md:177-181`; `intervention_types.md:5` |
| `compression_patterns.md` | Author in Stage 5 and in "compress this section" | `SKILL.md:246-257, 340-344` |
| `section_rhetorical_moves/*` | Author before drafting each section | `SKILL.md:161-170, 327` |

Three items inside `gate_semantic.md` are phrased as author duties even though the file is the
reviewer's: S9 "Pull names FROM the term-map when drafting" (`:75-76`), S15 "Maintain a
provenance note" and "New analysis code is committed to the correct repository" (`:115-120`), S17
"Before citing a computed number, verify the input" (`:126-129`). The red-team is told to cite
only `M#` and `S#` rule IDs (`red_team_protocol.md:25-27`), never checklist items or principle
numbers, which is how the author kept the two review vocabularies apart.

**Reading:** the author did not expect the drafting agent to hold every rule in mind at once.
The author drafts under `craft_reference.md` and the per-edit mechanical list; the semantic gate
is applied by a separate reader who returns concrete fixes for the author to apply
(`red_team_protocol.md:24-27, 37`). The three author-phrased S-items are the ones that cannot be
performed after the fact by a reviewer (a provenance note has to be kept while writing; a number
has to be validated before it is typed), so they are stated where the reviewer will look for
them but must be done by the author. Evidence for the split being deliberate rather than
accidental: `DESIGN.md:96-100` says the failure the v3.0.0 redesign fixed was self-certification
("the agent that wrote the prose graded its own audit and skipped the greps"), and the remedy
described there is adding an independent pass, not moving rules off the author.

## 6. Ambiguities and contradictions, with evidence and a reading

### 6.1 The "join midway from an existing draft" path has no procedure

`USAGE.md:24` and the mode table at `USAGE.md:33` tell the user to say "Build
project_context.md from my draft; ask me only about the gaps." `SKILL.md:44` offers only two
ways to create a missing `project_context.md`: story mode or brainstorming. No file says how the
draft-based path differs.

**Reading:** it is brainstorming with the draft as pre-answered questions. The same instruction
pattern appears for a notebook at `story_mode.md:5` and `USAGE.md:26` ("read my notebook first
and skip the questions it answers"). It is not a third workflow.

### 6.2 Where Draft 0 sits relative to Stage 2 (Architecture)

The Stage 3 order lists Draft 0 as the first section draft (`SKILL.md:206`), which places
Architecture (Stage 2) before it. Three other places write Draft 0 immediately after the project
context with no Architecture step mentioned: `brainstorming_guide.md:174-178`, the "I'm starting a
new paper" recipe (`SKILL.md:362`), and story mode step 7 (`story_mode.md:116-132`), where the
skeleton and page map are produced in the same step as Draft 0 and "Stage 2 (Architecture) then
refines the step 7 page map" (`story_mode.md:163`). `CLAUDE.md:65` places topic-sentence-first
drafting "between Architecture (section outline) and full drafting".

**Reading:** Draft 0 needs only the project context and may precede or accompany Architecture;
Architecture must precede the Evaluation draft because the figure plan and claim assignments
feed it (`SKILL.md:190-196`). The "enforced order" at `SKILL.md:206` orders the sections, and
Draft 0 is first because it is the first prose, not because Stage 2 must already be complete.
Evidence: Draft 0's stated purpose is to be a thinking tool written before experiments are
designed (`editorial_principles.md:9-22`; `DESIGN.md:40-50`), which is earlier than a figure plan.

### 6.3 Three different things are called "the three gates"

- `README.md:52-59` and `DESIGN.md:82-92`: the three style FILES (mechanical, semantic, craft).
- `red_team_protocol.md:12-27`: WRITE → MECHANICAL GATE → INDEPENDENT RED-TEAM.
- `loop_mode.md:15-16`: ledger columns Mechanical | Semantic | Independent red-team, while the
  iteration at `loop_mode.md:31-37` lists four checks (mechanical, semantic, craft, red-team).

**Reading:** the author had two kinds of check in mind, things a regex catches and things only a
reader catches (`DESIGN.md:84-90`), plus one process requirement that a reviewer who did not
write the text applies both before anything is called clean (`red_team_protocol.md:29-31`;
`loop_mode.md:49-51`). The count "three" is reused for different groupings and should not be read
as a defined term.

### 6.4 How often the red-team runs

`SKILL.md:125-127` says the gate "applies to every edit, including paragraph-level changes",
and step (c) of that gate is the red-team (`SKILL.md:140`). `red_team_protocol.md:8-10` scopes
the red-team to "every section draft or non-trivial rewrite". S31 says to re-run "after every
substantive change" (`gate_semantic.md:206`).

**Reading:** the greps and the line-by-line read run on every edit; a fresh reviewer runs on
every substantive change; one whole-paper closure review runs before shipping
(`gate_semantic.md:203-208`). The three statements are consistent under that reading, and no
file asks for a subagent on a one-word fix.

### 6.5 Three orderings for the advisor-simulation review

- `SKILL.md:336`: framing → structural rewrite → background deletion → evaluation strengthening
  → terminology tightening → claim-first conversion → compression.
- `intervention_types.md:81-89`: pass 1 (types 1, 2, 3, 5, 6) "during a major rewrite"; pass 2
  (types 4, 7, compression) "during the final editing pass".
- `editorial_principles.md:181`: P1 → P7 → P3 → P2 → P14 → P4.

`git log -S` shows the first two were in the initial commit (`15814d9`, 2026-03-24) and the
third arrived three days later (`e520a34`, 2026-03-27); none was written as a correction of
another. The `SKILL.md` list is the seven intervention types in numeric order with type 7
omitted and compression appended. Only `intervention_types.md` ties its ordering to a stage.

**Reading:** one review, with framing first and compression last and the structural items before
the polish items; the two-pass split in `intervention_types.md` is the only stage dependency the
author stated. The three lists are the same intent in three vocabularies.

### 6.6 Three severity scales

- Checklists: CRITICAL (structural, will cause rejection) / MAJOR (visible to reviewers) / MINOR
  (polish) at `SKILL.md:159`; present since the initial commit (`15814d9`).
- Semantic gate: MAJOR (reviewer-visible confusion) / CRITICAL (structural or logical
  incoherence), no MINOR, at `gate_semantic.md:7-8`; added in v3.0.0 (`d2319c0`, 2026-07-20).
- Story mode: critical (a claim is false, unsupported or untestable) / major (a venue reviewer
  would object) / minor (wording) at `story_mode.md:26-27`; added in v3.2.0 (`f9483fd`,
  2026-11-04).

**Reading:** accretion, not design. Each definition arrived in a different release and none
refers to the others. All three agree on the ordering and on "nothing CRITICAL or MAJOR left"
as the bar (`SKILL.md:140`; `story_mode.md:154`; `gate_semantic.md:203-205`).

### 6.7 Passive voice: "zero exceptions" versus "fix or justify"

M11 says "BANNED, zero exceptions, including methods and evaluation" (`gate_mechanical.md:76-78`).
The same file's header says "Every hit is either fixed or explicitly justified"
(`gate_mechanical.md:6-7`), and `SKILL.md:137` says "fix or justify every hit". The grep comment
says it "Over-catches on purpose" (`gate_mechanical.md:131`).

**Reading:** "justify" is for false positives of an over-broad grep (for example an adjectival
participle after "is"), not a licence to keep a passive construction. The rule itself admits no
exceptions; the grep does.

### 6.8 Hedging: "zero" in one place, required in another

`SKILL.md:105` and `craft_reference.md:39-41` say zero hedging. S18 adds a hedge "where the claim
outruns the evidence" and calls itself "the one place hedging is ADDED" (`gate_semantic.md:130-134`).
The conceptual register hedges design rationale (`craft_reference.md:97-118`).

**Reading:** the files resolve consistently when read together, and `craft_reference.md:117`
and `:186-189` state the resolution: measured results are never hedged in any register; design
rationale may be hedged in the position-paper register; S18 adds a calibrated hedge only to a
universal claim that outruns its evidence. The individual rule statements are worded as
absolutes and do not point to the exceptions, which is where the confusion comes from.

### 6.9 Rhetorical questions

`SKILL.md:109`: none outside introductions. M15: "only in an introduction, at most one"
(`gate_mechanical.md:93-94`). Conceptual register: "question-titled sections are allowed"
(`craft_reference.md:104`).

**Reading:** the base rule is at most one, in the introduction; the register relaxation is
explicit and limited to position papers (`craft_reference.md:99-101`).

### 6.10 One scaffolding step with three names

P6 says to write the paragraph labels (`\smartparagraph`) first (`editorial_principles.md:67-75`).
`SKILL.md:216-230` says to write topic sentences first and shows `%` purpose comments as the
LaTeX technique. `CLAUDE.md:65` calls the step "topic-sentence-first drafting".

**Reading:** one step. The label or comment is the contract (`SKILL.md:230`), the topic sentence
is its first fulfilment, the prose comes last.

### 6.11 Facts: what the agent checks versus what the human checks

`USAGE.md:61` says the skill "cannot know whether a number or a citation is right" and the user
must verify results and references. S15 (`gate_semantic.md:115-120`) and S17 (`:126-129`) are
CRITICAL semantic-gate items about numbers.

**Reading:** S15 asks for a traceable chain from the number in the `.tex` to a committed script
and a committed raw output; S17 asks that the input to that chain is not a degenerate or
mistyped extraction. Both can be checked by an agent with repository access. `USAGE.md:61` is
about the ends of the chain: whether the experiment and the cited paper actually say what the
paper says. The upstream files leave that with the human. Citations in particular have no check
at the fork point; the author's attempt to add one (S32) is on the unmerged branch described in
§1.

### 6.12 Figure spec file path

`USAGE.md:52` names the output `figure_spec.md`. The guide saves one file per figure at
`figures/figure_spec_[fig_id].md` (`figure_synthesis_guide.md:149`) and the generate and critique
modes read from that path (`:159`, `:216`).

**Reading:** the guide is the procedure an agent follows; `USAGE.md:52` is a shorthand in the
user-facing table.

### 6.13 Two items of small drift inside single files

- `editorial_principles.md:5` says "These 13 principles"; the file lists 14, with Principle 14
  appended after the summary table (`:167-175`) by commit `23d37e9` (2026-03-25, "Add mandatory
  style audit gate and Principle 14").
- `loop_mode.md:15` says "one column per gate" and names three; step 3 of the iteration runs
  four checks (`:31-37`). See §6.3.

## 7. Themes the author restates across files

These four ideas recur in nearly every file and are the clearest evidence of what the author
cared about. They are listed as observations with their sources, not as rules for this fork.

1. **The introduction is written twice and Draft 0 is never edited into the final.**
   `editorial_principles.md:9-22`; `SKILL.md:208-214`; `section_rhetorical_moves/introduction.md:7-11`;
   `brainstorming_guide.md:174-178`; `DESIGN.md:40-50`; `CLAUDE.md:60`.
2. **Draft comprehensively, compress as a separate stage, never pad.**
   `editorial_principles.md:47-55, 130-134`; `SKILL.md:246-259, 363`; `compression_patterns.md:87-105`;
   `DESIGN.md:52-56, 112-113`.
3. **Whoever wrote the text cannot certify it; "audited" without pasted evidence is invalid.**
   `red_team_protocol.md:3-6, 29-31`; `gate_mechanical.md:6-7`; `loop_mode.md:49-51`; `DESIGN.md:96-100`;
   `USAGE.md:60`.
4. **Iterate to closure; never hand off with deferred items.**
   `gate_semantic.md:203-208`; `SKILL.md:140`; `loop_mode.md:44-47`; `story_mode.md:145-154`.

## 8. What the fork point does not contain

Stated so that a future reader does not search for it.

- No procedure for building `project_context.md` from an existing draft (§6.1).
- No citation or bibliography check of any kind; the S32 gate exists only on the unmerged
  upstream branch `add-citation-verification-gate` (§1).
- No "render and inspect the PDF" gate as a separate rule; that is on the unmerged branch
  `add-artifact-gate`, while the fork point has the same idea as a sentence in S28
  (`gate_semantic.md:183-186`) and in `loop_mode.md:53-54`.
- No guidance file for the Abstract or the Background section; both appear only in the order at
  `SKILL.md:206` and in asides (`story_mode.md:121`; `gate_semantic.md:143-145`).
- No definition of the venue profile or sample-reading procedure beyond "read 3-5 recent
  accepted papers" (`editorial_principles.md:116`; `brainstorming_guide.md:110`;
  `story_mode.md:176`).
