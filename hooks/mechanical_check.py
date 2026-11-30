#!/usr/bin/env python3
"""PostToolUse hook (Write|Edit|MultiEdit): the mechanical greps on the .tex lines an edit changed.

In sessions where /paper-writing was invoked (paper_guard.py's record), after each edit of a .tex
file in the project, runs the text greps of every rule with an `author` block (the skill's
rules/*.yml and the project's .paper-writing/rules/*.yml, as scripts/review.py loads them) on the
changed lines, and tells the agent what matched. It never blocks or fails an edit: the result is
information for the agent, given as additionalContext.

The greps run on the text a reader sees, not on the LaTeX (scripts/tex_source.py): macro calls
are replaced by what the last probe build saw them print (scripts/tex_cache.py; the cache is
<project>/build/tex-printed.json), and a call the build has not seen yet reads as "?" until the
next build. Each hit is shown on the .tex line as written, the matched part in **bold**.

Changed lines: for Edit and MultiEdit, the lines of the file the new text now covers (every
place it occurs); for Write, the whole file.

Rules limited to some kinds of section (`applies.sections`) are asked only when the file's kind
is known; nothing declares a file's kind yet (section_kind), so those rules are left out for now.
"""
import difflib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILL / "scripts"))

CACHE = Path("build") / "tex-printed.json"     # relative to the project folder
PASS = ("Mechanical grep checks pass on the lines this edit changed. This is not a sign that the "
        "text is correct, only that it passed the mechanical checks.")


def say(text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": text}}))


def section_kind(project, path):
    """The kind of section a .tex file holds, as rules name kinds in `applies.sections`.
    Nothing declares it yet (a project file or the paper's state record could), so None."""
    return None


def changed_lines(tool, tool_input, tool_response, text):
    """The 1-based line numbers of `text` (the file after the edit) that the edit changed."""
    lines = text.split("\n")
    if tool == "Write":
        return set(range(1, len(lines) + 1))
    original = tool_response.get("originalFile") if isinstance(tool_response, dict) else None
    if isinstance(original, str):
        out = set()
        sm = difflib.SequenceMatcher(None, original.split("\n"), lines, autojunk=False)
        for op, _, _, j1, j2 in sm.get_opcodes():
            if op in ("replace", "insert"):
                out.update(range(j1 + 1, j2 + 1))
            elif op == "delete" and j1 < len(lines):
                out.add(j1 + 1)
        return out
    edits = tool_input.get("edits") if tool == "MultiEdit" else [tool_input]
    out = set()
    for e in edits or []:
        new = e.get("new_string") or ""
        if not new.strip():
            continue
        start = text.find(new)
        while start >= 0:
            first = text.count("\n", 0, start) + 1
            out.update(range(first, first + new.count("\n") + 1))
            start = text.find(new, start + len(new))
    return out


def marked(source_line, spans):
    """The source line with each (start, end) column span in **bold**."""
    out, last = [], 0
    for s, e in sorted(spans):
        if s < last:
            continue
        out += [source_line[last:s], "**", source_line[s:e], "**"]
        last = e
    out.append(source_line[last:])
    return "".join(out)


def check(project, path, tool, tool_input, tool_response):
    import regex                                  # rule patterns use regex, as review.py does
    import review
    from tex_source import Document, render

    text = Path(path).read_text(encoding="utf-8")
    lines = changed_lines(tool, tool_input, tool_response, text)
    if not lines:
        return None
    cache, note = {}, []
    cache_file = Path(project) / CACHE
    if cache_file.exists():
        cache = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        note.append(f"No macro cache at {CACHE} (scripts/tex_cache.py writes it after a build): "
                    "every macro call was read as \"?\".")
    doc = Document(text, cache.get("specs"))
    rendered = render(doc, cache)
    by_line = rendered.lines()
    source = text.split("\n")
    kind = section_kind(project, path)

    blocks = []
    for rule in review.load_rules(Path(project)).values():
        if not rule.get("author") or not review.applies(rule, kind):
            continue
        parts = []
        for g in rule.get("grep") or []:
            if g.get("target"):
                continue
            rx = regex.compile(g["pattern"], regex.I if "i" in (g.get("flags") or "") else 0)
            hits = []
            for n in sorted(lines):
                if n not in by_line:
                    continue
                line_text, spans = by_line[n]
                start_of_line = doc.line_starts[n - 1]
                cols = []
                for m in rx.finditer(line_text):
                    if m.end() <= m.start():
                        continue
                    srcs = spans[m.start():m.end()]
                    s = max(min(a for a, _ in srcs), start_of_line) - start_of_line
                    e = min(max(b for _, b in srcs) - start_of_line, len(source[n - 1]))
                    cols.append((s, e))
                if cols:
                    hits.append(f"- {n}: {marked(source[n - 1], cols)}")
            if hits:
                parts.append((g.get("hint") or g.get("action") or "").strip())
                parts += hits
        if parts:
            blocks.append(f"{rule['id']}: {rule.get('title', '')}\n" + "\n".join(p for p in parts if p))

    unwrapped = set(cache.get("unwrapped") or [])  # the probe cannot record these; a build won't help
    unresolved = sorted({(doc.line_of(c.pos), c.key) for c in rendered.unresolved
                         if doc.line_of(c.pos) in lines and c.name not in unwrapped})
    if unresolved:
        note.append("Read as \"?\" (not in the last build; checked again after the next build): "
                    + "; ".join(f"line {n} `{k}`" for n, k in unresolved[:10])
                    + (f"; and {len(unresolved) - 10} more" if len(unresolved) > 10 else ""))
    name = os.path.relpath(path, project)
    if not blocks:
        return "\n".join([PASS] + note)
    head = f"Mechanical grep checks on the lines this edit changed in {name}:"
    return "\n\n".join([head] + blocks + (["\n".join(note)] if note else []))


def main():
    event = json.load(sys.stdin)
    tool = event.get("tool_name")
    if tool not in ("Write", "Edit", "MultiEdit"):
        return
    tool_input = event.get("tool_input") or {}
    path = os.path.realpath(tool_input.get("file_path") or "")
    if not path.endswith(".tex") or not os.path.isfile(path):
        return
    import paper_guard
    if not paper_guard.peek_state(event.get("session_id", "")).get("paper_session"):
        return
    project = paper_guard.project_dir(event)
    if not path.startswith(project + os.sep):
        return
    try:
        result = check(project, path, tool, tool_input, event.get("tool_response") or {})
    except ImportError as e:
        result = (f"Mechanical grep check did not run: {e}. It needs PyYAML, regex and "
                  "pylatexenc (python3 -m pip install --user pyyaml regex pylatexenc).")
    if result:
        say(result)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:          # never in the way of an edit
        say(f"Mechanical grep check failed ({type(e).__name__}: {e}); the edit itself is done.")
    sys.exit(0)
