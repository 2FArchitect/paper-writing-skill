# Loop Mode — Iterative Audit-and-Fix (for the `/loop` feature)

> Purpose: let a user run `/loop apply the paper-writing skill iteratively` (or "audit with loop") and have
> the skill run a RESUMABLE audit → red-team → fix cycle with NO further instructions. Each loop iteration is
> a self-contained unit that reads its state from disk, does the next chunk of work, and updates state — so
> progress survives context loss between iterations. The loop ends itself when the paper is clean.

## What the user types (invocation)
- `/loop apply the paper-writing skill iteratively`   ← self-paced; recommended
- `/loop audit with the paper-writing skill until clean`
- Scoped: `/loop audit §2 and §3 with the paper-writing skill`
No other detail is needed — this file supplies the obvious parts (which checks, in what order, when to stop).

## The durable ledger (memory across iterations)
Maintain `notes/AUDIT_LEDGER.md` in the paper directory: one row per section, one column per gate.

| Section | Mechanical (gate_mechanical) | Semantic (gate_semantic, every S item) | Independent red-team | Status |
|---------|---------------------------|---------------------------------|----------------------|--------|

Statuses: `PENDING` / `FINDINGS(n)` / `CLEAN`. Record, per section, the last
red-team findings — and **cite the exact rule ID for every fix** (`M#` / `S#`), so the ledger shows
which rule each iteration addressed (e.g. `§3.2: fixed 2× M11 passive, 1× M12 wordiness, 1× S13
gloss pile-up`). The rule ID is the provenance. This ledger IS the loop's memory — read it fresh at
the start of every iteration.

## One iteration (the repeatable unit)
1. Read `notes/AUDIT_LEDGER.md` (create it from the section list if absent) and `project_context.md`
   (the paper's controlling idea).
2. Select the next unit of work: the highest-priority section not yet `CLEAN` through all three gates
   (respect any user scope).
3. Run the three gates, plus the craft check (c), on that section (see `review_process.md`):
   a. MECHANICAL — fix or justify every hit the mechanical check reports after your edits (it runs
      the `author_profile/gate_mechanical.md` greps on its own on every changed `.tex` line).
   b. SEMANTIC — apply every S-numbered item in `author_profile/gate_semantic.md`: accessibility, coherence,
      consistency, rigor, honest positioning, figures.
   c. CRAFT — check the changed prose against `author_profile/craft_reference.md` (the register's
      positive rules).
   d. INDEPENDENT REVIEW — run the reviewers as `review_process.md` says ("Launch a pass"); they return findings.
4. Handle every finding as `review_process.md` says ("Handle the findings").
5. Re-run the gates on the fixed text. Zero surviving findings → mark the section `CLEAN`; else `FINDINGS(n)`.
6. Update `notes/AUDIT_LEDGER.md` (**rule IDs fixed** (`M#`/`S#`), findings, status).
   Rebuild the PDF if a section changed.
7. Emit a one-line iteration summary (section, rule IDs fixed, findings count, status).

## Stop condition (the loop ends itself)
End when EVERY in-scope section is `CLEAN` through all three gates (ledger all green) and the final closure reviewer has signed off (`author_profile/gate_semantic.md` S31): report the final
ledger and stop. If two consecutive iterations make no progress (the same findings survive), STOP and
surface the blocker instead of spinning.

## Rules
- The independent red-team MUST be a separate reviewer (fresh subagent), never the author self-checking —
  self-audit is the exact failure mode this protocol fixes.
- Keep each iteration small (one section, or one gate on a large section) so it fits a single loop tick.
- For FIGURES, "clean" requires a rendered-image inspection, not a checklist pass (a checklist-green figure
  can still be an illegible mess — verify by looking).
- Default section order = the paper's order; override with the user's scope.
