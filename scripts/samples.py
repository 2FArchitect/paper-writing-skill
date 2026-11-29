#!/usr/bin/env python3
"""Describe a venue's sample article for the writer: one agent per section, then one for the article.

Each agent is interviewed one step at a time (samples/section-steps.yml, samples/article-steps.yml). The
script checks every reply before asking the next step: enough items, quotations found word for word
in the text, no numbered section references, no counts, and for the article agent the record syntax
and the IDs it refers to. A failed check is sent back once for correction; a second failure stops the
run. Every question and reply is appended to a log, and each validated reply is saved, so a stopped
run continues from where it was.

Layout, under <project>/.paper-writing/samples/<article stem>/:
  sections/<NN>-<slug>/log.md           every turn, append-only
  sections/<NN>-<slug>/step-<id>.md     each validated reply
  sections/<NN>-<slug>/observations.md  the section's observations with IDs (the final step's reply)
  article/log.md, article/step-<id>.md  the same for the article agent
  index.json                            sections, kinds, IDs
  out/<stem>.analysis.md                the article-level observations (--assemble)
  out/<stem>.<NN>-<slug>.analysis.md    each section's text, then its observations (--assemble)

Usage (from anywhere; paths relative to --project):
  samples.py --project P --article style-examples/X.md --list
  samples.py --project P --article style-examples/X.md --section 5 [--model opus] [--effort high]
  samples.py --project P --article style-examples/X.md --section all
  samples.py --project P --article style-examples/X.md --lead
  samples.py --project P --article style-examples/X.md --assemble
  A run asks every remaining step in one session, like the review script. For testing, --one-step asks
  the next step and stops; the next call continues the same session. --dry-run prints what would be sent.

The agents are agents/samples-section.md and agents/samples-article.md, installed into ~/.claude/agents/ by
setup. The `claude` binary is $CLAUDE_BIN, else `claude` on PATH, else the newest one bundled with the
VS Code extension.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml  # PyYAML; setup installs it

SKILL = Path(__file__).resolve().parents[1]
SAMPLES = SKILL / "samples"
KINDS = ["intro", "background", "related-work", "design", "evaluation", "discussion", "conclusion",
         "abstract", "other"]
SHORT_WORDS = 150  # sections shorter than this (competing interests, acknowledgments, footnotes) can be
                   # skipped with --skip-short; the article agent sees them in the article either way
RECORD_KINDS = ["merge", "contradiction", "departure", "article", "keep", "covered", "rule"]
RULE_CHANGES = ["scope", "exception", "off", "new"]


# ---- the article

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


LINK_RX = re.compile(r"\[([^\]]*)\]\((?:https?://|#)[^)]*\)")  # [text](url) -> text
MATH_RX = re.compile(r"\\\\?[()]")                            # \( \) and \\( \\) inline-math wrappers


def clean(text):
    """The article's prose without link URLs and math wrappers: what the agents read, and what quotations
    are checked against, so that a quotation copied from either form matches."""
    return MATH_RX.sub("", LINK_RX.sub(r"\1", text))


def read_article(path):
    """title, [section dicts]: the top-level `## ` sections of a Markdown article, in order, cleaned."""
    lines = clean(path.read_text(encoding="utf-8")).splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    sections, cur = [], None
    for l in lines:
        if l.startswith("## "):
            cur = {"heading": l[3:].strip(), "lines": []}
            sections.append(cur)
        elif cur is not None:
            cur["lines"].append(l)
    out = []
    for i, s in enumerate(sections, 1):
        body = "\n".join(s["lines"]).strip("\n")
        out.append({"idx": i, "heading": s["heading"], "slug": slug(s["heading"]), "body": body,
                    "id": f"S{i}", "dir": f"{i:02d}-{slug(s['heading'])}",
                    "short": len(body.split()) < SHORT_WORDS})
    return title, out


def abstract_of(sections):
    return next((s["body"] for s in sections if re.fullmatch(r"abstract", s["heading"], re.I)), "")


def headings_of(path):
    return "\n".join(l.strip() for l in path.read_text(encoding="utf-8").splitlines()
                     if re.match(r"^#{2,3} ", l))


# ---- steps

def examples_by_step(text):
    """The examples file split at `## <step id>` headings: {step id: examples}. A file with no such
    headings is one block, used for every step that asks for examples."""
    parts = re.split(r"^## +(\S+)\s*$", text, flags=re.M)
    if len(parts) == 1:
        return {None: text.strip()}
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def load_steps(which, fills=None):
    """The steps file for 'section', 'article' or 'profile', with {{examples}}, {{record_forms}} and any
    extra {{name}} in `fills` filled in; each step gets the examples under its own `## <step id>`
    heading in <which>-examples.md."""
    data = yaml.safe_load((SAMPLES / f"{which}-steps.yml").read_text(encoding="utf-8"))
    examples = examples_by_step((SAMPLES / f"{which}-examples.md").read_text(encoding="utf-8"))
    forms = (data.get("record_forms") or "").strip()
    for st in data["steps"]:
        ex = examples.get(st["id"], examples.get(None, ""))
        if "{{examples}}" in st["ask"] and not ex:
            sys.exit(f"{which}-examples.md has no `## {st['id']}` part, which step {st['id']} asks for")
        ask = st["ask"].replace("{{examples}}", ex).replace("{{record_forms}}", forms)
        for k, v in (fills or {}).items():
            ask = ask.replace("{{" + k + "}}", v)
        st["ask"] = ask.strip()
    return data


# ---- checks on a reply

ITEM_RX = re.compile(r"^### +(.+?)\s*$", re.M)
QUOTE_RX = re.compile(r'"([^"\n]+?)"|“([^”\n]+?)”')  # every quoted span, however short, so pairs stay aligned
CURLY = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


CITE_RX = re.compile(r"\\?\[\s*\d+(?:\s*,\s*\d+)*\s*\\?\]")  # citation markers [6], \[ 6, 7\]
ELLIPSIS_RX = re.compile(r"…|\.\.\.")


def norm(s):
    """Text for comparing a quotation with its source: markup, citation markers, whitespace and case
    set aside, so that the check tests the words and not the transcription."""
    s = CITE_RX.sub(" ", clean(s).translate(CURLY))
    return re.sub(r"\s+", " ", s).strip().lower()


def parse_items(reply):
    """[(title, body)] for each `### title` item; the text before the first item is returned too."""
    parts = ITEM_RX.split(reply)
    pre = parts[0].strip()
    items = [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
    return pre, items


def quotations(text):
    return [a or b for a, b in QUOTE_RX.findall(text)]


def outside_quotes(text):
    return QUOTE_RX.sub(" ", text)


def missing_quotes(text, source):
    """Quotations not found in the source. A quotation with an ellipsis is checked part by part."""
    src = norm(source)
    out = []
    for q in quotations(text):
        parts = [p for p in (norm(x) for x in ELLIPSIS_RX.split(q)) if p]
        if parts and any(p not in src for p in parts):
            out.append(q)
    return out


SECTION_REF_RX = re.compile(r"\bSection\s+\d|\b\d+\.\d+\b(?!\s*%)|§")
COUNT_RX = re.compile(r"(?<![A-Za-z-])\d+")
ALLOWED_NUMBER_RX = re.compile(r"\b(?:Table|Tables|Figure|Figures|Fig\.)\s+\d+(?:\s*(?:,|and)\s*\d+)*")
ID_RX = re.compile(r"\bA\d+-[KG]\d+\b|\bA\d+\b|\bS\d+-\d+\b|\bS\d+\b|\b[A-Z]{1,2}\d{1,2}\b")  # observation and rule IDs

_KINDS_ALT = "|".join(RECORD_KINDS)


def strip_record_syntax(text):
    text = re.sub(rf"<({_KINDS_ALT})\b[^>]*>", " ", text)
    return re.sub(rf"</({_KINDS_ALT})>", " ", text)


def problems(reply, step, source, known_ids=None, headings=None, known=None):
    """The check failures for one reply, as sentences for the agent; [] when the reply passes.
    `known` carries what records may refer to: {"articles": [...], "rules": [...]} for the profile agent."""
    out = []
    plain = strip_record_syntax(reply)
    if step.get("check_quotes"):
        miss = missing_quotes(plain, source)
        if miss:
            out.append("These quotations are not in the text word for word (copy them exactly, or drop "
                       "the observation):\n" + "\n".join(f'  "{q}"' for q in miss))
    body = outside_quotes(plain)
    body = ID_RX.sub(" ", body)
    if step.get("no_section_refs"):
        refs = sorted(set(m.group(0) for m in SECTION_REF_RX.finditer(body)))
        if refs:
            out.append("These refer to a section by number; describe the situation by the content "
                       "instead: " + ", ".join(refs))
    if step.get("no_counts"):
        rest = ALLOWED_NUMBER_RX.sub(" ", body)
        nums = sorted(set(m.group(0) for m in COUNT_RX.finditer(rest)))
        if nums:
            out.append("These numbers appear outside quotations; use no counts, generalize instead: "
                       + ", ".join(nums))
    if step.get("records"):
        out += record_problems(reply, step, known_ids or set(), headings or [], known or {})
    if step.get("one_sentence"):
        for r in parse_records(reply):
            if r["kind"] != "keep":
                continue
            text = r.get("text", "").strip()
            if not text:
                out.append(f"The keep record for {r.get('ids')} has no `text:` line; write the lesson there.")
                continue
            if quotations(text):
                out.append(f"The lesson for {r.get('ids')} carries a quotation; the lesson is the thing to do, the observation holds the evidence: {text[:80]}")
            if len(re.findall(r"[.!?](?:\s|$)", text)) > 1:
                out.append(f"The lesson for {r.get('ids')} runs to more than one sentence: {text[:80]}")
    if step.get("require_kind"):
        km = re.search(r"^kind:\s*([a-z-]+)\s*$", parse_items(reply)[0], re.M | re.I)
        if not km or km.group(1).lower() not in KINDS:
            out.append("The first line must be `kind: ` followed by one of " + ", ".join(KINDS) + ".")
    return out


# ---- records (the article agent's replies)

RECORD_RX = re.compile(rf"<({_KINDS_ALT})\b([^>]*)>(.*?)</\1>", re.S)
ATTR_RX = re.compile(r'(\w+)="([^"]*)"')
FIELDS = ("why", "text", "question")


def parse_records(text):
    recs = []
    for m in RECORD_RX.finditer(text):
        kind, attrs, body = m.group(1), dict(ATTR_RX.findall(m.group(2))), m.group(3).strip()
        rec = {"kind": kind, **attrs}
        if kind == "article":
            rec["paragraphs"] = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        else:
            for f in FIELDS:
                fm = re.search(rf"^{f}:\s*(.*?)(?=^(?:{'|'.join(FIELDS)}):|\Z)", body, re.S | re.M)
                rec[f] = fm.group(1).strip() if fm else ""
        recs.append(rec)
    return recs


def split_ids(s):
    return [i.strip() for i in re.split(r"[,\s]+", s or "") if i.strip()]


def article_of(obs_id):
    """'A2' for a profile observation ID 'A2-K3'; None for a section ID."""
    m = re.match(r"(A\d+)-", obs_id)
    return m.group(1) if m else None


def record_problems(reply, step, known_ids, headings, known):
    if reply.strip().lower() == "none" and step.get("min_items", 0) == 0:
        return []
    recs = parse_records(reply)
    out = []
    if not recs:
        return ["No records found. Use the record forms given in the question, and `none` if there is "
                "nothing to report."]
    leftover = RECORD_RX.sub("", reply).strip()
    if leftover:
        out.append("Text outside the records is not kept; put everything inside records: "
                   + leftover[:120].replace("\n", " ") + ("…" if len(leftover) > 120 else ""))
    articles, rules = known.get("articles"), known.get("rules")
    for r in recs:
        k = r["kind"]
        if k not in step["records"]:
            out.append(f"A <{k}> record does not belong in this step (expected: " + ", ".join(step["records"]) + ").")
        if k in ("merge", "contradiction"):
            groups = (r.get("ids") or "").split("|")
            ids = [i for g in groups for i in split_ids(g)]
            if k == "contradiction" and len(groups) != 2:
                out.append(f"A <contradiction> record needs two groups of IDs separated by `|`: ids=\"{r.get('ids')}\".")
            if len(ids) < 2:
                out.append(f"A <{k}> record needs at least two IDs: ids=\"{r.get('ids')}\".")
            bad = [i for i in ids if i not in known_ids]
            if bad:
                out.append(f"Unknown observation IDs in a <{k}> record: " + ", ".join(bad))
            if articles and k == "merge" and len({article_of(i) for i in ids if i in known_ids}) < 2:
                out.append(f"A <merge> record must join observations from more than one article: ids=\"{r.get('ids')}\".")
        if k == "departure":
            if articles is None:
                if r.get("section") not in headings:
                    out.append(f"A <departure> record names a section heading that is not in the article: "
                               f"section=\"{r.get('section')}\". Use the heading as printed.")
            else:
                if r.get("article") not in articles:
                    out.append(f"A <departure> record names an unknown article: article=\"{r.get('article')}\" "
                               f"(known: {', '.join(articles)}).")
                if r.get("checked") not in ("yes", "no"):
                    out.append("A <departure> record needs checked=\"yes\" or checked=\"no\".")
            bad = [i for i in split_ids(r.get("from")) if i not in known_ids]
            if bad:
                out.append("Unknown observation IDs in a <departure> record's from=: " + ", ".join(bad))
        if k == "keep":
            bad = [i for i in split_ids(r.get("ids")) if i not in known_ids]
            if bad:
                out.append("Unknown observation IDs in a <keep> record: " + ", ".join(bad))
        if k == "covered":
            bad = [i for i in split_ids(r.get("ids")) if i not in known_ids]
            if bad:
                out.append("Unknown observation IDs in a <covered> record: " + ", ".join(bad))
            if rules is not None and r.get("rule") not in rules:
                out.append(f"A <covered> record names an unknown rule: rule=\"{r.get('rule')}\".")
        if k == "rule":
            ch = r.get("change")
            if ch not in RULE_CHANGES:
                out.append(f"A <rule> record needs change= one of {', '.join(RULE_CHANGES)}: change=\"{ch}\".")
            if ch == "new":
                if r.get("id") != "new":
                    out.append('A new rule has id="new"; the script numbers it.')
                if not r.get("title"):
                    out.append("A new rule needs a title=.")
            elif rules is not None and r.get("id") not in rules:
                out.append(f"A <rule> record names an unknown rule: id=\"{r.get('id')}\".")
            if ch in ("scope", "new"):
                secs = split_ids(r.get("sections"))
                if not secs or any(s not in KINDS for s in secs):
                    out.append(f"A <rule> record with change=\"{ch}\" needs sections= from: " + ", ".join(KINDS))
        if k not in ("article", "covered", "keep") and not r.get("text"):  # a keep's text is checked by one_sentence
            out.append(f"A <{k}> record has no `text:` line.")
        if k != "article" and not r.get("why"):
            out.append(f"A <{k}> record has no `why:` line.")
        if k == "article" and not r.get("paragraphs"):
            out.append("The <article> record is empty.")
    return out


def count_items(reply, step):
    if step.get("records"):
        if reply.strip().lower() == "none":
            return 0
        recs = parse_records(reply)
        return sum(len(r["paragraphs"]) if r["kind"] == "article" else 1 for r in recs)
    return len(parse_items(reply)[1])


# ---- one agent session (claude -p, stream-json, one turn per step)

def claude_bin():
    if os.environ.get("CLAUDE_BIN"):
        return os.environ["CLAUDE_BIN"]
    if shutil.which("claude"):
        return shutil.which("claude")
    found = sorted(glob.glob(os.path.expanduser(
        "~/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude")))
    if not found:
        sys.exit("no claude binary: set CLAUDE_BIN or install the CLI")
    return found[-1]


class Session:
    def __init__(self, agent, cwd, model, effort, stderr_path, resume=None):
        cmd = [claude_bin(), "-p", "--input-format", "stream-json", "--output-format", "stream-json",
               "--verbose", "--agent", agent, "--setting-sources", "user,project", "--strict-mcp-config",
               "--permission-mode", "auto", "--model", model, "--effort", effort]
        if resume:
            cmd += ["--resume", resume]
        env = dict(os.environ, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS="1")
        self.stderr = open(stderr_path, "a")
        self.proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.stderr, text=True, bufsize=1)
        self.session_id = resume

    def ask(self, message):
        """Send one message; return (reply text, usage dict, seconds). Raises RuntimeError on a failed turn.
        usage["tool_uses"] counts the tool calls the agent made in the turn (its reads of files)."""
        start = time.time()
        self.proc.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": message}}) + "\n")
        self.proc.stdin.flush()
        tools = 0
        for line in self.proc.stdout:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "assistant":
                content = (ev.get("message") or {}).get("content") or []
                tools += sum(1 for c in content if isinstance(c, dict) and c.get("type") == "tool_use")
            if ev.get("type") == "result":
                if ev.get("is_error"):
                    raise RuntimeError(f"error result: {ev.get('result', '')}")
                self.session_id = ev.get("session_id") or self.session_id
                usage = dict(ev.get("usage") or {}, tool_uses=tools)
                return (ev.get("result") or "").strip(), usage, time.time() - start
        raise RuntimeError("the claude process ended before answering")

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=60)
        except Exception:
            self.proc.kill()
        self.stderr.close()


# ---- the log and the saved steps

def append(path, text):
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)


def log_session_id(log):
    if not log.is_file():
        return None
    ids = re.findall(r"session ([0-9a-f-]{8,})\)", log.read_text(encoding="utf-8"))
    return ids[-1] if ids else None


def quote_block(text):
    return "> " + text.replace("\n", "\n> ")


class Run:
    """One agent's interview over its steps, with checks, logging and saved replies."""

    def __init__(self, name, agent, workdir, steps, opening, source, cwd, model, effort, dry_run,
                 known_ids=None, headings=None, known=None):
        self.name, self.agent, self.dir, self.steps = name, agent, workdir, steps
        self.opening, self.source, self.cwd = opening, source, cwd
        self.model, self.effort, self.dry_run = model, effort, dry_run
        self.known_ids, self.headings, self.known = known_ids or set(), headings or [], known or {}
        self.log = workdir / "log.md"
        self.session = None

    def done(self):
        return [s["id"] for s in self.steps["steps"] if (self.dir / f"step-{s['id']}.md").is_file()]

    def pending(self):
        done = set(self.done())
        return [s for s in self.steps["steps"] if s["id"] not in done]

    def select(self, which):
        """The steps to run now: 'next', 'all', or one step id (only if it is the next pending one)."""
        pend = self.pending()
        if not pend:
            return []
        if which == "all":
            return pend
        if which == "next":
            return pend[:1]
        if which == pend[0]["id"]:
            return pend[:1]
        if which in {s["id"] for s in self.steps["steps"]}:
            sys.exit(f"{self.name}: step '{which}' is not next; the next step is '{pend[0]['id']}' "
                     f"(done: {', '.join(self.done()) or 'none'})")
        sys.exit(f"{self.name}: unknown step '{which}'; steps: "
                 + ", ".join(s["id"] for s in self.steps["steps"]))

    def run(self, which):
        todo = self.select(which)
        if not todo:
            print(f"{self.name}: every step is done ({', '.join(self.done())})")
            return
        first = not self.done()
        if self.dry_run:
            if first:
                print(f"=== {self.name}: opening (sent with the first step)\n{self.opening}\n")
            for st in todo:
                print(f"=== {self.name}: step {st['id']}\n{st['ask']}\n")
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        resume = None if first else log_session_id(self.log)
        if not first and not resume:
            sys.exit(f"{self.name}: steps are done but {self.log} holds no session id; delete the "
                     f"step files to start over")
        self.session = Session(self.agent, self.cwd, self.model, self.effort, self.dir / "stderr.txt", resume)
        if first:
            append(self.log, f"# {self.name}: {self.agent} ({self.model}, effort {self.effort}, "
                             f"{time.strftime('%Y-%m-%d %H:%M')})\n\n## Opening (sent with the first step)\n\n"
                             f"{quote_block(self.opening)}\n\n")
        total = len(self.steps["steps"])
        try:
            for st in todo:
                n = next(i for i, s in enumerate(self.steps["steps"], 1) if s["id"] == st["id"])
                print(f"{self.name}: step {n} of {total} ({st['id']}) running at {time.strftime('%H:%M')}...", flush=True)
                self.step(st, with_opening=first)
                first = False
        finally:
            self.session.close()

    def turn(self, title, message, shown=None):
        """Send `message`; log `shown` (default: the message) under `title`, then the reply."""
        append(self.log, f"## {title} ({time.strftime('%Y-%m-%d %H:%M')})\n\n{quote_block(shown or message)}\n\n")
        try:
            reply, usage, secs = self.session.ask(message)
        except RuntimeError as e:
            append(self.log, f"**Stopped: this turn failed ({e}).** See {self.dir / 'stderr.txt'}.\n\n")
            sys.exit(f"{self.name}: turn failed; see {self.log}")
        append(self.log, f"{reply}\n\n*({secs:.0f} s; tokens in {usage.get('input_tokens', '?')}, cache read "
                         f"{usage.get('cache_read_input_tokens', '?')}, cache write "
                         f"{usage.get('cache_creation_input_tokens', '?')}, out {usage.get('output_tokens', '?')}; "
                         f"tool calls {usage.get('tool_uses', 0)}; session {self.session.session_id})*\n\n")
        print(f"{self.name}: {title}: {secs:.0f} s", flush=True)
        return reply

    def step(self, st, with_opening):
        ask = st["ask"]
        known_ids = self.known_ids
        if "{{records_so_far}}" in ask:  # the select step: this run's own records, labelled, as things to keep
            listing, labels = label_records(self.dir, self.steps)
            ask = ask.replace("{{records_so_far}}", listing or "(none)")
            known_ids = known_ids | set(labels)
        message = (self.opening + "\n\n" if with_opening else "") + ask
        reply = self.turn(f"Step {st['id']}: {st['title']}", message, shown=ask)  # the opening is logged once, above
        # Too few items: ask once whether there are more.
        need = st.get("min_items", 0)
        if count_items(reply, st) < need:
            append(self.log, f"**Check:** {count_items(reply, st)} item(s), fewer than {need}; asking to confirm.\n\n")
            reply = self.turn(f"Step {st['id']}: confirm", self.steps["confirm"].strip())
            if count_items(reply, st) < need:
                append(self.log, f"**Check failed:** still fewer than {need} items. Stopped.\n\n")
                sys.exit(f"{self.name}: step {st['id']} returned too few items twice; see {self.log}")
        # Content checks: one correction round.
        probs = problems(reply, st, self.source, known_ids, self.headings, self.known)
        if probs:
            append(self.log, "**Check:** problems sent back for correction:\n" + "\n".join(f"- {p}" for p in probs) + "\n\n")
            fix = ("The script found these problems in your reply:\n\n" + "\n\n".join(probs)
                   + "\n\nSend the complete reply again, corrected, in the same form.")
            reply = self.turn(f"Step {st['id']}: correction", fix)
            probs = problems(reply, st, self.source, known_ids, self.headings, self.known)
            if probs:
                append(self.log, "**Check failed:**\n" + "\n".join(f"- {p}" for p in probs) + "\n\nStopped.\n\n")
                sys.exit(f"{self.name}: step {st['id']} failed its checks twice; see {self.log}")
        append(self.log, "**Check:** ok\n\n")
        (self.dir / f"step-{st['id']}.md").write_text(reply + "\n", encoding="utf-8")


# ---- the section agents

def section_opening(article_path, title, abstract, headings, sec):
    return (f"<document>\n<source>{article_path.name}</source>\n<title>{title}</title>\n"
            f"<abstract>\n{abstract}\n</abstract>\n<headings>\n{headings}\n</headings>\n"
            f"<section heading=\"{sec['heading']}\">\n{sec['body']}\n</section>\n</document>")


def write_observations(sec, reply, path):
    """The final step's reply as the section's observations file, with IDs; returns the kind."""
    pre, items = parse_items(reply)
    km = re.search(r"^kind:\s*([a-z-]+)", pre, re.M | re.I)
    kind = km.group(1).lower() if km else "other"
    if kind not in KINDS:
        kind = "other"
    lines = [f"heading: {sec['heading']}", f"kind: {kind}", f"section: {sec['id']}", ""]
    for n, (t, body) in enumerate(items, 1):
        lines += [f"### {sec['id']}-{n}: {t}", body, ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return kind


OBS_RX = re.compile(r"^### +(S\d+-\d+): *(.*?)\s*\n(.*?)(?=^### |\Z)", re.S | re.M)


def read_observations(path):
    text = path.read_text(encoding="utf-8")
    head = dict(re.findall(r"^(heading|kind|section):\s*(.*)$", text, re.M))
    obs = [{"id": i, "title": t, "text": b.strip()} for i, t, b in OBS_RX.findall(text)]
    return head, obs


# ---- the article agent

def article_opening(article_path, article_text, sections, obs_by_idx):
    blocks = []
    for sec in sections:
        head, obs = obs_by_idx[sec["idx"]]
        inner = "\n".join(f"<observation id=\"{o['id']}\" title=\"{o['title']}\">\n{o['text']}\n</observation>"
                          for o in obs)
        blocks.append(f"<section heading=\"{sec['heading']}\" kind=\"{head.get('kind', 'other')}\" id=\"{sec['id']}\">\n"
                      f"{inner}\n</section>")
    return (f"<document>\n<source>{article_path.name}</source>\n<document_content>\n{article_text}\n"
            f"</document_content>\n</document>\n\n<section_observations>\n" + "\n\n".join(blocks)
            + "\n</section_observations>")


# ---- assembling the output files

def ids_of(r):
    return set(i for g in (r.get("ids") or "").split("|") for i in split_ids(g))


LABEL_OF = {"duplicates": "M", "contradictions": "C", "departures": "D", "article": "G"}


def label_records(workdir, steps):
    """The article agent's own records so far, labelled M1.., C1.., D1.., G1.. in step order, as a listing
    for the select step and a {label: record} map. Article paragraphs are labelled one each."""
    listing, labels = [], {}
    for st in steps["steps"]:
        tag = LABEL_OF.get(st["id"])
        p = workdir / f"step-{st['id']}.md"
        if not tag or not p.is_file():
            continue
        n = 0
        for r in parse_records(p.read_text(encoding="utf-8")):
            items = r["paragraphs"] if r["kind"] == "article" else [r]
            for it in items:
                n += 1
                label = f"{tag}{n}"
                labels[label] = it if r["kind"] == "article" else r
                text = it if r["kind"] == "article" else r.get("text", "")
                head = "" if r["kind"] == "article" else f" ({r['kind']} of {r.get('ids') or r.get('section') or ''})"
                listing.append(f"{label}{head}: {text}")
    return "\n\n".join(listing), labels


def lead_summary(ws):
    """What the article agent's records say, from the saved step files: (article-level paragraphs, the
    section observation IDs they consumed, departures by section heading, the kept IDs or None). When the
    select step has run, only kept records and kept section observations go into the output files; without
    it (an older run), everything does. Which of two overlapping records to keep is the agent's call, made
    in the select step."""
    steps = load_steps("article")
    recs = []
    for st in steps["steps"]:
        p = ws / "article" / f"step-{st['id']}.md"
        if p.is_file():
            recs += parse_records(p.read_text(encoding="utf-8"))
    _, labels = label_records(ws / "article", steps)
    keeps = [r for r in recs if r["kind"] == "keep"]
    selected = (ws / "article" / "step-select.md").is_file()
    kept = set(i for r in keeps for i in split_ids(r.get("ids"))) if selected else None
    # The lesson written for each kept ID replaces the observation in the output files.
    lessons = {i: r.get("text", "").strip() for r in keeps for i in split_ids(r.get("ids")) if r.get("text", "").strip()}

    def key(x):  # a record or an article paragraph, by content, since the labels come from a separate parse
        return x if isinstance(x, str) else (x["kind"], x.get("ids") or x.get("section") or "", x.get("text", ""))

    label_of = {key(v): l for l, v in labels.items()}

    def lesson_for(rec_or_para):
        """The kept lesson for one of the agent's own records, or None when it was not kept (or, in a run
        without a select step, the record's own text)."""
        if kept is None:
            return rec_or_para if isinstance(rec_or_para, str) else rec_or_para["text"]
        l = label_of.get(key(rec_or_para))
        return lessons.get(l) if l in kept else None

    consumed, paras, departures = set(), [], {}
    for r in recs:
        if r["kind"] in ("merge", "contradiction"):
            consumed |= ids_of(r)
            x = lesson_for(r)
            if x:
                paras.append(x)
        elif r["kind"] == "article":
            paras += [x for x in (lesson_for(p) for p in r["paragraphs"]) if x]
        elif r["kind"] == "departure":
            x = lesson_for(r)
            if x:
                departures.setdefault(r.get("section"), []).append(x)
    return paras, consumed, departures, (kept, lessons) if selected else None


def kept_observations(obs, consumed, kept):
    """A section's lines as the output carries them: merged observations are left to the article-level file;
    when the select step has run, only kept observations appear, each as the lesson written for it."""
    if kept is None:
        return [o["text"] for o in obs if o["id"] not in consumed]
    ids, lessons = kept
    return [lessons.get(o["id"], o["text"]) for o in obs if o["id"] not in consumed and o["id"] in ids]


def assemble(ws, stem, article_path, title, sections, obs_by_idx):
    article_paras, consumed, departures, kept = lead_summary(ws)
    recs = [{"kind": "departure", "section": h} for h in departures]
    out = ws / "out"
    out.mkdir(exist_ok=True)
    (out / f"{stem}.analysis.md").write_text(
        f"# {title}: analysis of the article as a whole\n\nFrom {article_path.name}.\n\n"
        + "\n\n".join(article_paras) + "\n", encoding="utf-8")
    written = [out / f"{stem}.analysis.md"]
    for sec in sections:
        head, obs = obs_by_idx[sec["idx"]]
        lines = kept_observations(obs, consumed, kept) + departures.get(sec["heading"], [])
        path = out / f"{stem}.{sec['dir']}.analysis.md"
        path.write_text(f"# {sec['heading']} (kind: {head.get('kind', 'other')}), from {article_path.name}\n\n"
                        f"{sec['body']}\n\n---\n\nAnalysis\n\n" + "\n\n".join(lines) + "\n", encoding="utf-8")
        written.append(path)
    unused = [r for r in recs if r["kind"] == "departure" and r.get("section") not in {s["heading"] for s in sections}]
    for r in unused:
        print(f"warning: departure for unknown section {r.get('section')!r} not written", file=sys.stderr)
    return written


# ---- the venue profile: all articles' observations merged, one run per kind of section, plus rules

PARA_SPLIT = re.compile(r"\n\s*\n")


def article_registry(samples_dir):
    """Stable A-numbers for the articles under <project>/.paper-writing/samples/ that have output files:
    articles.json lists them in the order they were first seen, and new ones are appended."""
    path = samples_dir / "articles.json"
    reg = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    for d in sorted(p for p in samples_dir.iterdir() if p.is_dir() and (p / "out").is_dir() and (p / "index.json").is_file()):
        if "@" in d.name:  # a comparison run (--tag), not an article
            continue
        if d.name not in reg:
            reg.append(d.name)
    path.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    return {f"A{i}": stem for i, stem in enumerate(reg, 1)}


def profile_inputs(samples_dir, registry, kind):
    """For one kind ('article' for the article level): per A-number, its title, the files the agent may read,
    and its observations with IDs A<n>-K<i> (section kind) or A<n>-G<i> (article level). The observations
    come from the structured sources (each section's observations file and the article agent's records),
    not from the prose output files, so an observation with several paragraphs stays one observation."""
    inputs = {}
    for a, stem in registry.items():
        d = samples_dir / stem
        index = json.loads((d / "index.json").read_text(encoding="utf-8"))
        article_paras, consumed, departures, kept = lead_summary(d)
        if kind == "article":
            files = [d / "out" / f"{stem}.analysis.md"]
            texts, tag = article_paras, "G"
        else:
            files, texts, tag = [], [], "K"
            for s in index["sections"]:
                if s.get("kind") != kind:
                    continue
                files.append(d / "out" / f"{stem}.{s['dir']}.analysis.md")
                obs_path = d / "sections" / s["dir"] / "observations.md"
                if obs_path.is_file():
                    texts += kept_observations(read_observations(obs_path)[1], consumed, kept)
                texts += departures.get(s["heading"], [])
        files = [f for f in files if f.is_file()]
        if not texts:
            continue
        inputs[a] = {"title": index["title"], "article": index["article"], "files": files,
                     "obs": [{"id": f"{a}-{tag}{i}", "text": t} for i, t in enumerate(texts, 1)]}
    return inputs


def profile_opening(kind, inputs):
    what = "the article as a whole" if kind == "article" else f"sections of kind {kind}"
    arts = "\n".join(f"{a}: {v['title']} ({v['article']}); files you may read: "
                     + ", ".join(str(f) for f in v["files"]) for a, v in inputs.items())
    blocks = []
    for a, v in inputs.items():
        inner = "\n".join(f"<observation id=\"{o['id']}\">\n{o['text']}\n</observation>" for o in v["obs"])
        blocks.append(f"<article id=\"{a}\">\n{inner}\n</article>")
    return (f"The profile under construction is for {what}.\n\n<articles>\n{arts}\n</articles>\n\n"
            f"<observations>\n" + "\n\n".join(blocks) + "\n</observations>")


def load_rule_files(folders):
    rules = {}
    for folder in folders:
        for path in sorted(glob.glob(str(folder / "*.yml"))):
            rule = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
            if isinstance(rule, dict) and rule.get("id"):
                rules[str(rule["id"])] = (rule, Path(path))
    return rules


def rules_text(rules):
    """The author's view of every rule, one block each, for the profile agent's rules step."""
    out = []
    for rid, (rule, _) in rules.items():
        author = rule.get("author") or {}
        body = (author.get("text") or "").strip() or "\n".join(f"- {q}" for q in author.get("questions") or [])
        if not body:
            continue
        secs = ((rule.get("applies") or {}).get("sections") or [])
        where = f" (applies to: {', '.join(secs)})" if secs else ""
        exc = rule.get("exceptions") or []
        out.append(f"[{rid}] {rule.get('title', '')}{where}\n{body}"
                   + ("\nExceptions: " + " ".join(str(e) for e in exc) if exc else ""))
    return "<rules>\n" + "\n\n".join(out) + "\n</rules>"


def write_venue_rules(recs, rules, kind, out_dir, source_note):
    """Rule records -> YAML files in <project>/.paper-writing/samples-rules/. Returns the paths written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    existing = load_rule_files([out_dir])
    next_v = 1 + max([int(r[1:]) for r in existing if re.fullmatch(r"V\d+", r)] or [0])
    for r in recs:
        if r["kind"] != "rule":
            continue
        ch = r["change"]
        if ch == "new":
            rid = f"V{next_v}"
            next_v += 1
            # One text for both: the author reads it as the rule, the writing reviewer is asked whether the
            # section follows it (the reviewer's standing instructions cover "does not apply"). The why is
            # the venue's practice; the record's own why (which observations, which articles) is provenance
            # and goes to notes.
            why = f"This is how the venue's articles write their {kind} sections; a reader here expects it."
            rule = {"id": rid, "title": r.get("title", ""), "severity": None,
                    "applies": {"sections": split_ids(r.get("sections"))},
                    "source": [source_note], "exceptions": [], "grep": [], "notes": r.get("why", ""),
                    "author": {"text": r["text"], "why": why},
                    "writing": {"text": r["text"], "why": why}}
        else:
            base = existing.get(r["id"], rules.get(r["id"]))
            if not base:
                continue
            rule = json.loads(json.dumps(base[0]))  # a deep copy without YAML anchors
            rid = rule["id"]
            rule["source"] = list(rule.get("source") or []) + [source_note]
            rule["notes"] = ((rule.get("notes") or "") + " " + f"Venue ({kind}): {r.get('text', '')}").strip()  # why stays in the log
            meta = ("id", "title", "severity", "applies", "merged", "source", "exceptions", "grep", "grep_hits_only", "notes")
            style_actors = [k for k in rule if k not in meta and k != "facts"]
            # The venue describes style, so a change never reaches the facts reviewer. Where the rule has a
            # facts block, rule-level fields (applies, exceptions) would, so the change goes into the style
            # actors' texts instead.
            has_facts = "facts" in rule

            def add_to_style_texts(sentence):
                for k in style_actors:
                    block = rule.get(k) or {}
                    if block.get("text"):
                        block["text"] = block["text"].rstrip() + "\n" + sentence + "\n"
                    else:
                        block.setdefault("questions", []).append(sentence)
                    rule[k] = block

            if ch == "scope":
                secs = split_ids(r.get("sections"))
                if has_facts:
                    add_to_style_texts(f"At this venue this applies only to these sections: {', '.join(secs)}.")
                else:
                    rule["applies"] = dict(rule.get("applies") or {}, sections=secs)
            elif ch == "exception":
                if has_facts:
                    add_to_style_texts("Venue exception: " + r["text"])
                else:
                    rule["exceptions"] = list(rule.get("exceptions") or []) + [r["text"]]
            elif ch == "off":
                for k in style_actors:
                    del rule[k]
        path = out_dir / f"{rid}-{slug(rule.get('title') or rid)[:40]}.yml"
        for old in out_dir.glob(f"{rid}-*.yml"):  # one file per rule id
            if old != path:
                old.unlink()
        path.write_text(dump_rule(rule), encoding="utf-8")
        written.append(path)
        existing[rid] = (rule, path)
    return written


class _Dumper(yaml.SafeDumper):
    pass


def _str_presenter(dumper, s):
    if "\n" in s:  # multi-line texts as readable literal blocks, as the skill's rule files write them
        return dumper.represent_scalar("tag:yaml.org,2002:str", s.rstrip("\n") + "\n", style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", s)


_Dumper.add_representer(str, _str_presenter)


def dump_rule(rule):
    return yaml.dump(rule, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=100)


def assemble_profile(kind, inputs, recs, out_path, n_articles):
    """The profile file for one kind. First the observations the select step kept, which the author reads
    before drafting; then, under a reference heading, everything else: merged observations not kept,
    both-ways contradictions, departures and single-article observations. Covered observations are left
    out: the author already has the rule."""
    def reported(ids):
        n = len({article_of(i) for i in ids if article_of(i)})
        return "reported in every article" if n >= n_articles else f"reported in {n} of {n_articles} articles"

    covered = set(i for r in recs if r["kind"] == "covered" for i in split_ids(r.get("ids")))
    kept_sets = [frozenset(split_ids(r.get("ids"))) for r in recs if r["kind"] == "keep"]
    kept_ids = set().union(*kept_sets) if kept_sets else set()
    contras = [ids_of(r) for r in recs if r["kind"] == "contradiction"]
    consumed, keep, ref = set(), [], []
    for r in recs:
        if r["kind"] == "merge" and any(ids_of(r) <= c for c in contras):
            consumed |= ids_of(r)
            continue
        if r["kind"] in ("merge", "contradiction"):
            ids = ids_of(r)
            consumed |= ids
            both_ways = "both ways" in (r.get("text", "") + " " + r.get("why", "")).lower()
            entry = (len({article_of(i) for i in ids}), f"{r['text']} ({reported(ids)})")
            (keep if frozenset(ids) in kept_sets and not both_ways else ref).append(entry)
    for r in recs:
        if r["kind"] == "departure":
            title = inputs.get(r.get("article"), {}).get("title", r.get("article"))
            checked = "" if r.get("checked") == "yes" else " (the article's text was not checked)"
            ref.append((0, f"{r['text']} (one article, {title}{checked})"))
    singles = [o for v in inputs.values() for o in v["obs"] if o["id"] not in consumed and o["id"] not in covered]
    for o in singles:
        (keep if o["id"] in kept_ids else ref).append((0, o["text"] + (" (one article)" if o["id"] in kept_ids else "")))
    keep.sort(key=lambda e: -e[0])
    ref.sort(key=lambda e: -e[0])
    what = "the article as a whole" if kind == "article" else kind + " sections"
    lines = [f"# Venue profile: {what}", "",
             "From " + ", ".join(f"{a}: {v['article']}" for a, v in inputs.items()) + ".", "",
             "## Read before drafting", ""]
    for _, text in keep:
        lines += [text, ""]
    if not keep:
        lines += ["(nothing kept by the select step)", ""]
    lines += ["## Reference", "", "Also observed, left out of the drafting load: either way is venue practice, "
              "or one article only, or no writer would do otherwise.", ""]
    for _, text in ref:
        lines += [text, ""]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# ---- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".", help="the paper's folder (default: the current folder)")
    ap.add_argument("--article", help="the sample article (Markdown), relative to --project")
    ap.add_argument("--list", action="store_true", help="show the sections and where each run stands")
    ap.add_argument("--section", help="section index from --list, or 'all'")
    ap.add_argument("--lead", action="store_true", help="run the article agent (needs every section's observations)")
    ap.add_argument("--assemble", action="store_true", help="write the output files from the saved replies")
    ap.add_argument("--all", action="store_true",
                    help="for one article: every long section, then the article agent, then assemble")
    ap.add_argument("--profile", action="store_true",
                    help="merge every article's output files into the venue profile and the venue rules; "
                         "needs no --article")
    ap.add_argument("--kind", help="with --profile: one kind only (a section kind, or 'article')")
    ap.add_argument("--one-step", action="store_true",
                    help="run only the next step, then stop (for testing); the default runs every remaining "
                         "step in one session, like the review script")
    ap.add_argument("--steps", help="a step id to run (it must be the next one); overrides --one-step")
    ap.add_argument("--model", default="opus")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--skip-short", action="store_true",
                    help=f"with --section all: skip sections under {SHORT_WORDS} words (competing interests, acknowledgments)")
    ap.add_argument("--partial", action="store_true",
                    help="with --lead or --assemble: proceed although some sections have no observations yet "
                         "(for testing the merge on a few sections)")
    ap.add_argument("--dry-run", action="store_true", help="print what would be sent; send nothing")
    ap.add_argument("--tag", help="run into a separate workspace, <article>@<tag>, for comparing models or prompts; "
                                  "such workspaces never enter the venue profile")
    a = ap.parse_args()

    which = a.steps or ("next" if a.one_step else "all")
    project = Path(a.project).resolve()
    samples_dir = project / ".paper-writing/samples"

    if a.profile:
        return run_profile(a, project, samples_dir, which)

    if not a.article:
        ap.error("give --article (or --profile)")
    article_path = (project / a.article).resolve()
    if not article_path.is_file():
        sys.exit(f"no such article: {article_path}")
    title, sections = read_article(article_path)
    if not sections:
        sys.exit(f"{article_path}: no `## ` headings; the script splits on them")
    stem = article_path.stem
    ws = project / ".paper-writing/samples" / (stem + (f"@{a.tag}" if a.tag else ""))
    index_path = ws / "index.json"

    def obs_file(sec):
        return ws / "sections" / sec["dir"] / "observations.md"

    if a.list:
        steps = load_steps("section")["steps"]
        print(f"{title}\n{article_path}\nworkspace: {ws}\n")
        for sec in sections:
            d = ws / "sections" / sec["dir"]
            done = [s["id"] for s in steps if (d / f"step-{s['id']}.md").is_file()]
            kind = read_observations(obs_file(sec))[0].get("kind", "") if obs_file(sec).is_file() else ""
            note = " (short; skipped with --skip-short)" if sec["short"] and not done else ""
            print(f"  {sec['idx']:2d}  {sec['heading']:<45} {kind:<12} steps done: {', '.join(done) or '-'}{note}")
        asteps = load_steps("article")["steps"]
        adone = [s["id"] for s in asteps if (ws / "article" / f"step-{s['id']}.md").is_file()]
        print(f"\n  article agent: steps done: {', '.join(adone) or '-'}")
        return

    if a.all:  # the per-article sequence: every long section, then the lead, then assemble
        a.section, a.lead, a.assemble = "all", True, True

    if a.section:
        steps = load_steps("section")
        abstract, headings = abstract_of(sections), headings_of(article_path)
        if a.section == "all":
            chosen = [s for s in sections if not (a.skip_short and s["short"])]
            skipped = [s for s in sections if s not in chosen]
            if skipped:
                print("skipping short sections: " + ", ".join(s["heading"] for s in skipped))
        else:
            chosen = [s for s in sections if str(s["idx"]) == a.section]
        if not chosen:
            sys.exit(f"no section {a.section}; run --list")
        todo = [s for s in chosen if not obs_file(s).is_file()]
        if len(chosen) > 1:
            print(f"{len(todo)} of {len(chosen)} sections still to run; the whole run then continues with "
                  + ("the article agent and assembly" if a.all else "nothing else"), flush=True)
        started = time.time()
        for k, sec in enumerate(chosen, 1):
            if len(chosen) > 1:
                print(f"\n[{k}/{len(chosen)}] section {sec['idx']} ({sec['heading']}), "
                      f"{(time.time() - started) / 60:.0f} min elapsed", flush=True)
            d = ws / "sections" / sec["dir"]
            run = Run(f"section {sec['idx']} ({sec['heading']})", "samples-section", d, steps,
                      section_opening(article_path, title, abstract, headings, sec),
                      source="\n".join([title, abstract, sec["body"]]), cwd=project,
                      model=a.model, effort=a.effort, dry_run=a.dry_run)
            run.run(which)
            final = d / f"step-{steps['steps'][-1]['id']}.md"
            if final.is_file() and not obs_file(sec).is_file():
                kind = write_observations(sec, final.read_text(encoding="utf-8"), obs_file(sec))
                print(f"section {sec['idx']}: observations written ({kind}): {obs_file(sec)}")
        if not a.all:
            return

    if a.lead or a.assemble:
        missing = [s for s in sections if not obs_file(s).is_file() and not (a.skip_short and s["short"])]
        if missing and not a.partial:
            sys.exit("these sections have no observations yet: "
                     + ", ".join(f"{s['idx']} ({s['heading']})" for s in missing) + " (or pass --partial)")
        if missing:
            print("partial: no observations for " + ", ".join(s["heading"] for s in missing), file=sys.stderr)
        # A short section that was skipped has no observations; it still appears in the article the
        # lead reads, and gets an output file with its text and no observations.
        obs_by_idx = {s["idx"]: (read_observations(obs_file(s)) if obs_file(s).is_file()
                                 else ({"heading": s["heading"], "kind": "other", "section": s["id"]}, []))
                      for s in sections}
        index = {"article": article_path.name, "title": title,
                 "sections": [{"idx": s["idx"], "heading": s["heading"], "dir": s["dir"],
                               "kind": obs_by_idx[s["idx"]][0].get("kind", "other"),
                               "ids": [o["id"] for o in obs_by_idx[s["idx"]][1]]} for s in sections]}
        ws.mkdir(parents=True, exist_ok=True)
        index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    if a.lead:
        if a.all:
            print("\nsections done; running the article agent", flush=True)
        steps = load_steps("article")
        article_text = clean(article_path.read_text(encoding="utf-8"))
        known = {o["id"] for _, obs in obs_by_idx.values() for o in obs}
        run = Run("article", "samples-article", ws / "article", steps,
                  article_opening(article_path, article_text, sections, obs_by_idx),
                  source=article_text + "\n" + "\n".join(o["text"] for _, obs in obs_by_idx.values() for o in obs),
                  cwd=project, model=a.model, effort=a.effort, dry_run=a.dry_run,
                  known_ids=known, headings=[s["heading"] for s in sections])
        run.run(which)
        if not a.all:
            return

    if a.assemble:
        if a.all:
            print("\narticle agent done; assembling the output files", flush=True)
        asteps = load_steps("article")["steps"]
        adone = [s["id"] for s in asteps if (ws / "article" / f"step-{s['id']}.md").is_file()]
        if len(adone) < len(asteps):
            print(f"note: the article agent has done {len(adone)} of {len(asteps)} steps; assembling from "
                  f"what exists", file=sys.stderr)
        for p in assemble(ws, stem, article_path, title, sections, obs_by_idx):
            print(p)
        return

    ap.error("give --list, --section, --lead, --assemble, --all or --profile")


def run_profile(a, project, samples_dir, which):
    """--profile: for each kind of section present in the articles' outputs, and for the article level,
    interview the profile agent and write the profile file and the venue rules."""
    if not samples_dir.is_dir():
        sys.exit(f"{samples_dir} does not exist; run the per-article steps first")
    registry = article_registry(samples_dir)
    if not registry:
        sys.exit("no article has output files yet (run --all for each article first)")
    rules = load_rule_files([SKILL / "rules", project / ".paper-writing/rules"])
    rtext = rules_text(rules)
    kinds_present = set()
    for stem in registry.values():
        index = json.loads((samples_dir / stem / "index.json").read_text(encoding="utf-8"))
        kinds_present |= {s.get("kind") for s in index["sections"] if s.get("kind") and s.get("kind") != "other"}
    kinds = [k for k in KINDS if k in kinds_present] + ["article"]
    if a.kind:
        if a.kind not in kinds:
            sys.exit(f"no outputs for kind '{a.kind}'; kinds with outputs: {', '.join(kinds)}")
        kinds = [a.kind]
    prof_dir = samples_dir / "profile"
    rules_dir = project / ".paper-writing/samples-rules"
    for kind in kinds:
        inputs = profile_inputs(samples_dir, registry, kind)
        if len(inputs) < 1:
            print(f"profile {kind}: no observations; skipped")
            continue
        steps = load_steps("profile", fills={"rules": rtext})
        known_ids = {o["id"] for v in inputs.values() for o in v["obs"]}
        source = "\n".join(f.read_text(encoding="utf-8") for v in inputs.values() for f in v["files"]) + "\n" + rtext
        run = Run(f"profile {kind}", "samples-profile", prof_dir / kind, steps, profile_opening(kind, inputs),
                  source=source, cwd=project, model=a.model, effort=a.effort, dry_run=a.dry_run,
                  known_ids=known_ids, known={"articles": list(inputs), "rules": list(rules)})
        run.run(which)
        final = prof_dir / kind / f"step-{steps['steps'][-1]['id']}.md"
        if final.is_file() and not a.dry_run:
            recs = []
            for st in steps["steps"]:
                p = prof_dir / kind / f"step-{st['id']}.md"
                if p.is_file():
                    recs += parse_records(p.read_text(encoding="utf-8"))
            out = assemble_profile(kind, inputs, recs, prof_dir / f"{kind}.md", len(registry))
            print(f"profile {kind}: {out}")
            note = f".paper-writing/samples/profile/{kind}.md ({time.strftime('%Y-%m-%d')})"
            for p in write_venue_rules(recs, rules, kind, rules_dir, note):
                print(f"venue rule: {p}")
    if rules_dir.is_dir() and any(rules_dir.glob("*.yml")) and not a.dry_run:
        code = subprocess.call([sys.executable, str(SKILL / "scripts/check_rules.py"), str(rules_dir)])
        print("venue rules " + ("validate" if code == 0 else "FAILED validation (see above)"))


if __name__ == "__main__":
    main()
