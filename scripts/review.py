#!/usr/bin/env python3
"""Ask a reviewer agent questions one at a time about one section of the article.

How to run a review: the skill's review_process.md (included in SKILL.md).

Each question is one rule from the skill's rules/*.yml that has a block for this reviewer (the agent
name without its "reviewer-" prefix: reviewer-facts asks the `facts` blocks, reviewer-writing the
`writing` blocks; rules/SCHEMA.md). A rule whose `applies.sections` names section kinds is asked only
for a section of one of those kinds. The last question is always `anything`.

Greps: each rule's greps are run here, and each match, with where it is and about ten words either
side, goes into that rule's question. A rule with no matches is asked without them, or not at all
when the rule has `grep_hits_only: true`. What a grep runs on depends on the reviewer and the
grep's `target`:
  writing  text greps: the section in the review copy (Markdown), `<line>: …`
  facts    text greps: the section's .tex files, read as the text they print (tex_source.py, with
           the macro cache tex_cache.py writes), each hit shown in the source as `<file>:<line>: …`;
           `target: bib`: the .bib files the paper's \\bibliography names, `<file>:<line>: …`
A grep with nothing to run on (another target, or no main .tex known for the facts reviewer) is
printed for the reviewer to run.

The paper's own additions live in <project>/.paper-writing/:
  rules/*.yml        a file with the same `id` as a skill rule replaces it; one with no actor blocks
                     switches it off; any other id is a project rule, asked like the skill's.
  agents/<actor>.md  the project's additions to the reviewer's instructions (e.g. agents/facts.md for
                     reviewer-facts), sent as part of the opening message.

The reviewers are Claude Code agents (the skill's agents/, which the plugin supplies).

TODO: the greps were written for LaTeX; on the Markdown review copy some
over-match (M1's `---` matches table separator rows). Modify the expressions to read Markdown.
"""
import argparse
import glob
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import regex  # rule patterns use the regex package, not re (POSIX classes such as [[:alnum:]] work)
import yaml  # PyYAML

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from expand_includes import render_block  # noqa: E402  (one renderer for the author's and the reviewers' views)

INTERVIEW = SKILL / "scripts/agent-interview.py"
HITS_INTRO = "These passages match this rule's search, which over-catches on purpose."
TEX_NOTE = ("In .tex files the search ran on the text as it prints (each macro as the text it printed "
            "in the last build, \"?\" for one not built yet); each hit is shown in the source.")
ANYTHING = ("Anything else: report any other problem you noticed in the section under review "
            "that no earlier question covered, in the same format.")

def load_rules(project):
    """The skill's rules, with the project's files replacing those of the same id, by id."""
    rules = {}
    for folder in (SKILL / "rules", project / ".paper-writing/rules"):
        for path in sorted(glob.glob(str(folder / "*.yml"))):
            with open(path, encoding="utf-8") as f:
                rule = yaml.safe_load(f)
            if not isinstance(rule, dict) or "id" not in rule:
                sys.exit(f"{path}: not a rule file (rules/SCHEMA.md)")
            rules[str(rule["id"])] = rule
    return rules


def applies(rule, kind):
    sections = (rule.get("applies") or {}).get("sections") or []
    return kind == "all" or not sections or kind in sections


# ---- the text under review, and the passages a rule's greps match in it

class Lines:
    """Text a reviewer's greps run on: one item per line, (label, text, spans, source, start).
    `spans` is None when `text` is what the reviewer reads (Markdown, .bib); for a .tex line it maps
    each character of the rendered `text` to its span in the file, `source` is the line as written
    and `start` the file offset of that line. `note` is said once in a question with hits here."""

    def __init__(self, items, note=None):
        self.items = items
        self.note = note


def review_text(review_copy, section):
    """(line number, line) for each line of the text under review, comment and blank lines left out."""
    lines = review_copy.read_text(encoding="utf-8").splitlines()
    if section == "all":
        start, end = 0, len(lines)
    else:
        start = next(i for i, l in enumerate(lines) if re.match(rf"^# {re.escape(section)} ", l))
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("# ")), len(lines))
    out = []
    for n in range(start, end):
        line = lines[n]
        if not line.strip() or line.lstrip().startswith("<!--"):
            continue
        if re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line):  # a Markdown table separator row holds no prose
            continue
        line = re.sub(r"^(\s*)!\[", r"\1[", line)  # the "!" of Markdown image syntax is not prose
        out.append((n + 1, line))
    return out


CONTEXT_WORDS = 10  # either side of a match: about one average sentence (craft_reference.md, ~21-word mean)


def snippet(line, m):
    before = line[:m.start()].split()
    after = line[m.end():].split()
    left = ("…" if len(before) > CONTEXT_WORDS else "") + " ".join(before[-CONTEXT_WORDS:])
    right = " ".join(after[:CONTEXT_WORDS]) + ("…" if len(after) > CONTEXT_WORDS else "")
    return f"{left} **{m.group(0)}** {right}".strip()


def source_snippet(source, spans, start, m):
    """Like snippet, for a match in rendered .tex text: the matched part shown in the source line."""
    srcs = spans[m.start():m.end()]
    s = max(min(a for a, _ in srcs), start) - start
    e = min(max(b for _, b in srcs) - start, len(source))
    before, after = source[:s].split(), source[e:].split()
    left = ("…" if len(before) > CONTEXT_WORDS else "") + " ".join(before[-CONTEXT_WORDS:])
    right = " ".join(after[:CONTEXT_WORDS]) + ("…" if len(after) > CONTEXT_WORDS else "")
    return f"{left} **{source[s:e]}** {right}".strip()


def hits(rule, sources):
    """(hits, notes): each match of the rule's greps in the text `sources` has for the grep's target,
    as `label: …context **match** context…`; all of them (a cap could leave out the ones that
    matter). `notes` are the notes of the sources that had hits."""
    out, notes = [], []
    for g in rule.get("grep") or []:
        lines = sources.get(g.get("target"))
        if lines is None:
            continue
        rx = regex.compile(g["pattern"], regex.I if "i" in (g.get("flags") or "") else 0)
        before = len(out)
        for order, (label, text, spans, source, start) in enumerate(lines.items):
            for m in rx.finditer(text):
                if spans is None:
                    out.append((order, m.start(), f"{label}: {snippet(text, m)}"))
                elif m.end() > m.start():
                    out.append((order, m.start(), f"{label}: {source_snippet(source, spans, start, m)}"))
        if len(out) > before and lines.note and lines.note not in notes:
            notes.append(lines.note)
    return [t for _, _, t in sorted(set(out))], notes


def tex_lines(project, section, heading, main):
    """Lines for the facts reviewer's text greps (the section's .tex, rendered; None when no main
    .tex is known) and its `bib` greps (the .bib files the paper names)."""
    from tex_cache import load_sources
    from tex_source import LatexGroupNode, load_cache, normalize, render, render_nodes_text

    cache = load_cache(project)
    main = main or cache.get("main")
    if not main or not Path(main).is_file():
        print("note: no main .tex (give --tex-main, or build the macro cache with tex_cache.py), so "
              "the facts reviewer's greps are printed for it to run", file=sys.stderr)
        return {}
    docs, _ = load_sources(str(Path(main).resolve()))

    # the section: its \section to the next one, across the files in reading order
    heads = []                                   # (doc index, line, title, starred)
    for i, (_, doc) in enumerate(docs):
        for call in doc.calls:
            if call.name == "section" and call.args:
                starred = bool(call.args[0])
                title = next((a for a in reversed(call.args) if a), None)
                text = render_nodes_text(doc, title, cache)[0] if title else ""
                heads.append((i, doc.line_of(call.pos), text, starred))
    if section == "all":
        start, end = (0, 1), (len(docs), 0)
    else:
        want = normalize(heading.split(" ", 1)[1] if " " in heading else heading).casefold()
        pick = [k for k, h in enumerate(heads) if normalize(h[2]).casefold() == want]
        if not pick and section.isdigit():
            numbered = [k for k, h in enumerate(heads) if not h[3]]
            pick = numbered[int(section) - 1:int(section)]
        if not pick:
            print(f"note: no \\section matches '{heading}' in the .tex, so the facts reviewer's text "
                  "greps are printed for it to run", file=sys.stderr)
            start = None
        else:
            k = pick[0]
            start = heads[k][:2]
            end = heads[k + 1][:2] if k + 1 < len(heads) else (len(docs), 0)
    sources = {}
    if start is not None:
        items = []
        for i, (path, doc) in enumerate(docs):
            if (i, 10 ** 9) < start or (i, 0) >= end:
                continue
            rendered = render(doc, cache).lines()
            source = doc.text.split("\n")
            rel = Path(path).relative_to(project) if Path(path).is_relative_to(project) else Path(path)
            for n in range(1, len(source) + 1):
                if (i, n) < start or (i, n) >= end or n not in rendered:
                    continue
                text, spans = rendered[n]
                if text.strip():
                    items.append((f"{rel}:{n}", text, spans, source[n - 1], doc.line_starts[n - 1]))
        sources[None] = Lines(items, TEX_NOTE)

    bibs, items = [], []
    for path, doc in docs:
        for call in doc.calls:
            if call.name in ("bibliography", "addbibresource") and call.args and call.args[0]:
                names = "".join(getattr(n, "chars", "") for n in call.args[0]
                                if not isinstance(n, LatexGroupNode))
                for name in filter(None, (x.strip() for x in names.split(","))):
                    bib = Path(main).parent / (name if name.endswith(".bib") else name + ".bib")
                    if bib.is_file() and bib not in bibs:
                        bibs.append(bib)
    for bib in bibs:
        rel = bib.relative_to(project) if bib.is_relative_to(project) else bib
        for n, line in enumerate(bib.read_text(encoding="utf-8").split("\n"), 1):
            if line.strip():
                items.append((f"{rel}:{n}", line, None, None, 0))
    if bibs:
        sources["bib"] = Lines(items)
    return sources


def grep_aid(rule):
    """The rule's greps as shell lines for the reviewer to run, each with the rule's action and hint."""
    out = []
    for g in rule.get("grep") or []:
        tail = " · ".join(x for x in (g.get("action"), g.get("hint")) if x)
        target = g.get("target")
        where = " (the .bib files)" if target == "bib" else f" (run on the {target})" if target else ""
        flags = "-rn" + ("i" if "i" in (g.get("flags") or "") else "") + "E"
        flags += " --include='*.bib'" if target == "bib" else ""
        pat = g["pattern"].replace("'", "'\\''")
        dashes = " --" if pat.startswith("-") else ""
        out.append(f"# {rule['id']}{where}" + (f": {tail}" if tail else ""))
        out.append(f"grep {flags}{dashes} '{pat}'")
    return out


def rule_message(rule, actor, sources):
    """The question for one rule, or None when its block says to ask only on grep hits and there are
    none. `sources`: {grep target: Lines} for the greps run here; the others are printed."""
    msg = f"Question {rule['id']}:\n\n{render_block(rule, actor).strip()}"
    if sources is not None:
        found, notes = hits(rule, sources)
        if found:
            msg += "\n\n" + " ".join([HITS_INTRO] + notes) + "\n\n" + "\n".join(found)
        elif rule.get("grep_hits_only"):
            return None
        rest = [g for g in rule.get("grep") or [] if g.get("target") not in sources]
        lines = grep_aid({**rule, "grep": rest}) if rest else []
    else:
        lines = grep_aid(rule)
    if lines:
        msg += "\n\nGrep aid:\n```bash\n" + "\n".join(lines) + "\n```"
    return msg


def questions(rules, actor, kind, sources):
    """The messages for this reviewer, in random order: every rule with a block for `actor` that applies
    to `kind`. `anything` is always last."""
    chosen = [r for r in rules.values() if r.get(actor) and applies(r, kind)]
    random.shuffle(chosen)
    return [m for m in (rule_message(r, actor, sources) for r in chosen) if m] + [ANYTHING]


def project_instructions(actor, project):
    """The project's additions to this reviewer's instructions, for the opening message, or ""."""
    path = project / ".paper-writing/agents" / f"{actor}.md"
    if not path.is_file():
        return ""
    return "This project's instructions for you:\n\n" + path.read_text(encoding="utf-8").strip()


def section_heading(review_copy, n):
    for line in review_copy.read_text(encoding="utf-8").splitlines():
        if re.match(rf"^# {re.escape(n)} ", line):
            return line[2:].strip()
    sys.exit(f"no section '# {n} …' in {review_copy}; rebuild the paper first")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--agent", required=True, help="reviewer-facts or reviewer-writing (the plugin's agents/)")
    ap.add_argument("--project", default=".", help="the paper's folder (default: the current folder)")
    ap.add_argument("--section", help="section number, e.g. 4; or 'all' for the whole article (closure pass)")
    ap.add_argument("--kind", help="the section's kind, as rules name it in `applies.sections` (e.g. intro, "
                                   "evaluation, related-work); required with a section number")
    ap.add_argument("--resume", metavar="SESSION_ID", help="continue a review with --ask")
    ap.add_argument("--ask", action="append", metavar="TEXT",
                    help="what you say to the reviewer (repeatable). With --resume: a follow-up "
                         "message. On a new review: added to the opening message, for instructions "
                         "specific to this review (what a draft leaves out, which figure changed), "
                         "never earlier findings, decisions or other author notes")
    ap.add_argument("--review-copy", default="build/markdown/main.md",
                    help="the compiled article, relative to --project (default: %(default)s)")
    ap.add_argument("--tex-main", help="the paper's main .tex, for the facts reviewer's greps "
                                       "(default: the one the macro cache was built from)")
    ap.add_argument("--report", help="report file (default: a new file in notes/review-reports/)")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--dry-run", action="store_true", help="print the messages; send nothing")
    a = ap.parse_args()

    project = Path(a.project).resolve()
    actor = a.agent.removeprefix("reviewer-")
    reports = project / "notes/review-reports"

    if a.resume:
        if not (a.ask and a.report):
            ap.error("--resume needs --ask and the original --report")
        opening, msgs = None, a.ask
    else:
        if not a.section:
            ap.error("give --section (or --resume)")
        review_copy = project / a.review_copy
        heading = None
        if a.section == "all":
            kind = "all"
            opening = ("The whole article is under review: every section is the section under "
                       "review, and findings may be about any part of it.")
        else:
            if not a.kind:
                ap.error("give --kind with --section (the section's kind, as rules name it in applies.sections)")
            heading = section_heading(review_copy, a.section)
            kind = a.kind
            opening = f"The section under review is {heading} (\"# {heading}\" in the review copy)."
        extra = project_instructions(actor, project)
        if extra:
            opening += "\n\n" + extra
        if a.ask:
            opening += "\n\n" + "\n\n".join(t.strip() for t in a.ask)
        rules = load_rules(project)
        named = sorted({k for r in rules.values() for k in (r.get("applies") or {}).get("sections") or []})
        if kind != "all" and kind not in named:
            print(f"note: no rule names the kind '{kind}', so only the rules for every section are asked. "
                  f"Kinds the rules name: {', '.join(named)}.", file=sys.stderr)
        if actor == "writing":
            sources = {None: Lines([(str(n), line, None, None, 0)
                                    for n, line in review_text(review_copy, a.section)])}
        elif actor == "facts":
            sources = tex_lines(project, a.section, heading, a.tex_main)
        else:
            sources = None
        msgs = questions(rules, actor, kind, sources)

    if a.dry_run:
        if opening:
            print(f"=== Opening\n{opening}\n")
        for i, m in enumerate(msgs, 1):
            print(f"=== Message {i} of {len(msgs)}\n{m}\n")
        return

    reports.mkdir(parents=True, exist_ok=True)
    report = Path(a.report).resolve() if a.report else \
        reports / f"{'whole' if a.section == 'all' else 's' + a.section}-{a.agent}-{time.strftime('%Y-%m-%d-%H%M')}.md"
    with tempfile.TemporaryDirectory() as tmp:  # the messages, for the interview script; the report quotes them all
        run = Path(tmp)
        (run / "questions.md").write_text("\n---\n".join(msgs) + "\n", encoding="utf-8")
        cmd = [sys.executable, str(INTERVIEW), "--agent", a.agent,
               "--cwd", str(project), "--questions", str(run / "questions.md"), "--report", str(report),
               "--model", a.model, "--effort", a.effort]
        if opening:
            (run / "opening.md").write_text(opening + "\n", encoding="utf-8")
            cmd += ["--opening", str(run / "opening.md")]
        else:
            cmd += ["--resume", a.resume]
        code = subprocess.call(cmd)
    sys.exit(code)


if __name__ == "__main__":
    main()
