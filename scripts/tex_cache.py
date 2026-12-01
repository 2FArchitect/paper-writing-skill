#!/usr/bin/env python3
"""Learn what each macro call in a paper prints, from one probe build, and save it as a cache.

  tex_cache.py --main paper/source/main.tex --build-dir build [--compare-pdf build/pdf/main.pdf]

Run after the paper's own build (scripts/postbuild.sh runs it; a paper's build calls that last): the probe build reuses that build's .aux and .bbl, so citations
and cross-references print as they do in the paper. The paper's files are not changed and nothing
is written to the build folder except the cache (--out, default <build dir>/tex-printed.json),
which hooks/mechanical_check.py reads.

How (LuaLaTeX only):
  1. Parse the main file and every file it \\input's or \\include's (tex_source.py). Every macro
     call in the document body gets an id.
  2. Run LuaLaTeX once in a temporary folder with texprobe/pwprobe.sty loaded before the main file.
     As TeX reads each source line, the probe inserts \\pwB{id} before each call and \\pwE{id}
     after it; in between a LuaTeX attribute carries the id, and the probe records, as each page
     is shipped out, which characters carry which id. Attributes add nothing to the page.
  3. Cache, for each call as written (arguments included), the text it printed, and for each
     macro whose every call printed the same of its arguments, a template ("\\emph prints argument
     1"). A call written the same way that printed different text in two places is not cached.

If a marker breaks a command (one that must come first in a table cell, say), LuaLaTeX reports an
error next to the marker; that macro is left unwrapped and the probe runs again (--retries). The
next time, the probe starts with the macros the existing cache left unwrapped, so a build normally
costs one LuaLaTeX run (--fresh tries them all again).
--compare-pdf checks that the probe build's text equals the paper's own PDF (poppler's pdftotext).

Environment: TEXINPUTS and the rest are passed to LuaLaTeX as they are; the probe's folder is put
first in TEXINPUTS. TEXMFOUTPUT is set to the temporary folder so the probe may write its record.
Needs pylatexenc and LuaLaTeX (TeX Live).
"""
import argparse
import datetime
import difflib
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tex_source import (BUILTIN, NEVER_WRAP, PLACEHOLDER, Document, find_specs,  # noqa: E402
                        normalize, render_nodes_text)

PROBE = Path(__file__).resolve().parent / "texprobe"
AUX_EXT = {".aux", ".bbl", ".toc", ".lof", ".lot", ".out", ".nav", ".snm", ".bcf", ".xml",
           ".glo", ".gls", ".idx", ".ind"}


def luastr(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif o < 32 or o == 127:
            out.append("\\%03d" % o)
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


# ---- the sources

def input_target(doc, call, base):
    if call.name not in ("input", "include", "subfile") or not call.args or not call.args[0]:
        return None
    name = "".join(getattr(n, "chars", "") for n in call.args[0]).strip()
    if not name:
        return None
    path = os.path.normpath(os.path.join(base, name))
    if not os.path.splitext(path)[1]:
        path += ".tex"
    return path if os.path.isfile(path) else None


def load_sources(main):
    """[(abs path, Document)] for the main file and the files it reads, in reading order; and the
    macro specs found in them."""
    base = os.path.dirname(main)
    first = Document(open(main, encoding="utf-8").read())
    specs = find_specs(first)
    order, seen = [], set()

    def visit(path):
        if path in seen:
            return
        seen.add(path)
        text = open(path, encoding="utf-8").read()
        doc = Document(text, specs)
        specs.update(find_specs(doc))
        order.append((path, doc))
        for call in doc.calls:
            target = input_target(doc, call, base)
            if target:
                visit(target)

    visit(main)
    # parse once more with every file's definitions known
    docs = [(p, Document(d.text, specs)) for p, d in order]
    return docs, specs


# ---- the markers

def wrapped(call, excluded):
    return call.name not in NEVER_WRAP and call.name not in BUILTIN and call.name not in excluded


def plan(docs, excluded):
    """Global ids, the parent of each wrapped call, and the rewritten lines of each file."""
    calls, parent, files = [], {}, {}
    for path, doc in docs:
        inserts = []                                   # (position, order, text)
        gids = {}
        for call in doc.calls:
            if not wrapped(call, excluded):
                continue
            gid = len(calls)
            calls.append((path, doc, call))
            gids[id(call)] = gid
            anc = call.parent                          # the nearest wrapped call around this one
            while anc is not None and id(anc) not in gids:
                anc = anc.parent
            if anc is not None:
                parent[gid] = gids[id(anc)]
            depth, p = 0, call.parent
            while p is not None:
                depth += 1
                p = p.parent
            node = call.node
            inserts.append((call.pos, (1, depth), "\\pwB{%d}" % gid))
            post = node.macro_post_space or ""
            if not call.args and call.name.isalpha() and "\n" in post:
                stop, text = call.end, "\\pwE{%d}%%" % gid      # the line ends after it: keep
            elif not call.args and call.name.isalpha():           # the end of line swallowed
                stop, text = node.pos + node.len, "\\pwE{%d}" % gid
            else:
                stop, text = call.end, "\\pwE{%d}" % gid
            inserts.append((stop, (0, -depth), text))
        if not inserts:
            continue
        lines = doc.text.split("\n")
        by_line = {}
        for pos, order, text in inserts:
            line = doc.line_of(pos)
            col = pos - doc.line_starts[line - 1]
            by_line.setdefault(line, []).append((col, order, text))
        rewritten = {}
        for line, items in by_line.items():
            old = lines[line - 1]
            new, last = [], 0
            for col, _, text in sorted(items):
                new.append(old[last:col])
                new.append(text)
                last = col
            new.append(old[last:])
            rewritten[line] = (old, "".join(new))
        files[path] = rewritten
    return calls, parent, files


def write_inject(path, parent, files):
    with open(path, "w", encoding="utf-8") as f:
        f.write("return {\nparent = {")
        f.write(",".join("[%d]=%d" % (k, v) for k, v in sorted(parent.items())))
        f.write("},\nfiles = {\n")
        for p, lines in files.items():
            f.write("[%s] = {\n" % luastr(p))
            for n, (old, new) in sorted(lines.items()):
                f.write("[%d] = {%s, %s},\n" % (n, luastr(old), luastr(new)))
            f.write("},\n")
        f.write("}}\n")


# ---- the probe build

def lualatex_path(given):
    if given:
        return given
    found = shutil.which("lualatex")
    if found:
        return found
    texbin = os.environ.get("TEXBIN")
    if texbin and os.path.exists(os.path.join(texbin, "lualatex")):
        return os.path.join(texbin, "lualatex")
    sys.exit("lualatex not found: put it on PATH, set TEXBIN, or pass --lualatex")


MARKER = re.compile(r"\\pw([BE])\{(\d+)\}")
LOOK_BACK = 5      # source lines searched above an error for the marker before it


def errors_in(log, docs, files):
    """[(message, culprit id or None)] for each error in a LaTeX log. TeX shows the line it was
    reading and how far it had read ("l.38 \\bottomrule"); that text is found in the source lines
    as the probe rewrote them, and the culprit is the call of the last marker before that point
    (on that line or up to LOOK_BACK lines above: a call whose output ends a table row fails at
    the next row's command)."""
    lines = log.split("\n")
    texts = {}
    for path, doc in docs:
        rewritten = files.get(path, {})
        texts[path] = [rewritten[n][1] if n in rewritten else l
                       for n, l in enumerate(doc.text.split("\n"), 1)]
    found = []
    for i, line in enumerate(lines):
        if not line.startswith("! "):
            continue
        culprit = None
        for j in range(i + 1, min(i + 40, len(lines))):
            m = re.match(r"l\.(\d+) (.*)", lines[j])
            if not m:
                continue
            number, read = int(m.group(1)), m.group(2)
            if read.startswith("..."):
                read = read[3:]
            for path, text in texts.items():
                if number > len(text) or read not in text[number - 1]:
                    continue
                upto = text[number - 1][:text[number - 1].rfind(read) + len(read)]
                before = [upto] + [text[k - 1] for k in range(number - 1,
                                                              max(0, number - 1 - LOOK_BACK), -1)]
                for t in before:
                    marks = MARKER.findall(t)
                    if marks:
                        culprit = int(marks[-1][1])
                        break
                if culprit is not None:
                    break
            break
        found.append((line[2:].strip(), culprit))
    return found


def copy_aux(build_dir, work):
    """Copy the paper's .aux, .bbl and the like into the work folder; return how many."""
    copied = 0
    for f in glob.glob(os.path.join(build_dir, "*")):
        if os.path.isfile(f) and os.path.splitext(f)[1] in AUX_EXT:
            shutil.copy2(f, work)
            copied += 1
    return copied


def pdf_epoch(pdf):
    """The creation time of a PDF as a Unix time (poppler's pdfinfo), or None."""
    try:
        out = subprocess.run(["pdfinfo", "-isodates", pdf], capture_output=True, text=True).stdout
    except OSError:
        return None
    m = re.search(r"^CreationDate:\s*(\S+)", out, re.M)
    if not m:
        return None
    try:
        return int(datetime.datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def run_probe(lualatex, main, build_dir, work, docs, excluded, epoch=None):
    calls, parent, files = plan(docs, excluded)
    inject = os.path.join(work, "inject.lua")
    write_inject(inject, parent, files)
    out = os.path.join(work, "probe.json")
    if os.path.exists(out):
        os.remove(out)
    job = os.path.splitext(os.path.basename(main))[0]
    for f in glob.glob(os.path.join(work, job + ".*")):
        os.remove(f)
    copy_aux(build_dir, work)      # every run starts from the paper's own .aux, never the last run's
    env = dict(os.environ)
    # an empty entry (a trailing separator) stands for TeX's default search path
    env["TEXINPUTS"] = str(PROBE) + os.pathsep + (env.get("TEXINPUTS") or "")
    env.update(TEXMFOUTPUT=work, PWPROBE_LUA=str(PROBE / "pwprobe.lua"), PWPROBE_INJECT=inject,
               PWPROBE_OUT=out,
               # long log lines and error contexts, so errors_in can find them in the source
               max_print_line="10000", error_line="254", half_error_line="238")
    if epoch is not None:      # print the date and time the paper's PDF was built with
        env.update(SOURCE_DATE_EPOCH=str(epoch), FORCE_SOURCE_DATE="1")
    cmd = [lualatex, "-interaction=nonstopmode", "-output-directory=" + work, "-jobname=" + job,
           "\\RequirePackage{pwprobe}\\input{%s}" % os.path.basename(main)]
    subprocess.run(cmd, cwd=os.path.dirname(main), env=env, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    log = open(os.path.join(work, job + ".log"), encoding="utf-8", errors="replace").read()
    record = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None
    return calls, parent, record, errors_in(log, docs, files), os.path.join(work, job + ".pdf")


# ---- the cache

def printed_texts(calls, parent, record):
    """{gid: normalized text}: everything the call printed, its nested calls' output included."""
    per_id = {}
    for event in record["events"]:
        here = {}
        for gid, text in event:
            x = gid
            while x is not None:
                here.setdefault(x, []).append(text)
                x = parent.get(x)
        for gid, parts in here.items():
            per_id.setdefault(gid, []).append("".join(parts))
    texts = {}
    for gid in record["begun"]:
        texts[gid] = normalize(" ".join(per_id.get(gid, [])))   # one event per page
    return texts


def build_cache(calls, parent, record, specs):
    texts = printed_texts(calls, parent, record)
    exact, varying = {}, set()
    for gid, text in texts.items():
        key = calls[gid][2].key
        if key in exact and exact[key] != text:
            varying.add(key)
        exact.setdefault(key, text)
    for key in varying:
        exact.pop(key, None)
    cache = {"calls": exact, "templates": {}}

    by_name = {}
    for gid in texts:
        path, doc, call = calls[gid]
        if call.key in exact and call.args:
            by_name.setdefault(call.name, []).append((doc, call, exact[call.key]))
    templates = {}
    for name, obs in by_name.items():
        if len({c.key for _, c, _ in obs}) < 2:
            continue
        shows = {}                                 # arg index -> {True, False}
        first_order = {}
        for doc, call, text in obs:
            low = text.casefold()
            for k, nodes in enumerate(call.args):
                if not nodes:
                    continue
                arg, unresolved = render_nodes_text(doc, nodes, cache)
                if not arg or unresolved or PLACEHOLDER in arg:
                    continue
                at = low.find(arg.casefold())
                shows.setdefault(k, set()).add(at >= 0)
                if at >= 0 and k not in first_order:
                    first_order[k] = at
        if any(len(v) > 1 for v in shows.values()):
            continue
        printed = [k for k, v in shows.items() if v == {True}]
        # a template that prints nothing for a call that printed something would hide that
        # text from the greps (a \cite without its optional note): no template then
        if any(text and not any(k < len(call.args) and call.args[k] for k in printed)
               for _, call, text in obs):
            continue
        if printed:
            templates[name] = [{"arg": k} for k in sorted(printed, key=lambda k: first_order[k])]
        elif shows and all(text == "" for _, _, text in obs):
            templates[name] = []
    cache["templates"] = templates
    return cache, sorted(varying)


# ---- the check against the paper's own PDF

def pdf_text(pdf):
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True)
    if out.returncode:
        sys.exit("pdftotext failed on %s: %s" % (pdf, out.stderr.strip()))
    return [l for l in (re.sub(r"\s+", " ", x).strip() for x in out.stdout.split("\n")) if l]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--main", required=True, help="the paper's main .tex file")
    ap.add_argument("--build-dir", required=True, help="the folder holding the paper's .aux and .bbl")
    ap.add_argument("--out", help="the cache file (default: <build dir>/tex-printed.json)")
    ap.add_argument("--compare-pdf", help="the paper's own PDF: check the probe changed no text")
    ap.add_argument("--lualatex", help="path to lualatex (default: PATH, then $TEXBIN)")
    ap.add_argument("--retries", type=int, default=4, help="probe runs after the first (default 4)")
    ap.add_argument("--keep", action="store_true", help="keep the temporary folder and say where")
    ap.add_argument("--fresh", action="store_true",
                    help="try every macro again, not starting from the last cache's unwrapped ones")
    a = ap.parse_args()

    started = time.time()
    main_tex = os.path.abspath(a.main)
    build_dir = os.path.abspath(a.build_dir)
    out_path = os.path.abspath(a.out or os.path.join(build_dir, "tex-printed.json"))
    lualatex = lualatex_path(a.lualatex)
    docs, specs = load_sources(main_tex)

    work = tempfile.mkdtemp(prefix="tex-cache-")
    job = os.path.splitext(os.path.basename(main_tex))[0]
    if not os.path.exists(os.path.join(build_dir, job + ".aux")):
        print("warning: no %s.aux in %s: citations and references print as ?" % (job, build_dir))

    epoch = pdf_epoch(os.path.abspath(a.compare_pdf)) if a.compare_pdf else None
    # start from the macros the last cache had to leave unwrapped, so a normal build costs one run
    excluded = set()
    if not a.fresh and os.path.isfile(out_path):
        try:
            excluded = set(json.load(open(out_path, encoding="utf-8")).get("unwrapped") or [])
        except ValueError:
            pass
    runs, best = 0, None
    while True:
        runs += 1
        result = run_probe(lualatex, main_tex, build_dir, work, docs, excluded, epoch)
        calls, parent, record, errors, probe_pdf = result
        if best is not None and len(errors) >= len(best[3]):
            # leaving those macros unwrapped did not help: the errors are not the markers'
            excluded -= tried
            calls, parent, record, errors, probe_pdf = result = run_probe(
                lualatex, main_tex, build_dir, work, docs, excluded, epoch)
            runs += 1
            break
        best = result
        culprits = {calls[c][2].name for _, c in errors if c is not None and c < len(calls)}
        culprits -= excluded
        if culprits and runs <= a.retries:
            print("probe run %d: %d errors; leaving unwrapped: %s"
                  % (runs, len(errors), ", ".join("\\" + n for n in sorted(culprits))))
            tried = culprits
            excluded |= culprits
            continue
        break
    unexplained = [m for m, c in errors if c is None]
    if record is None:
        sys.exit("the probe build wrote no record; see %s/%s.log" % (work, job))
    if errors:
        print("probe run %d still has %d LaTeX errors (first: %s); results may be incomplete"
              % (runs, len(errors), errors[0][0]))
    if unexplained:
        print("errors without a marker nearby (the paper's own, or the probe's): %d" % len(unexplained))

    cache, varying = build_cache(calls, parent, record, specs)
    begun = set(record["begun"])
    cache = {
        "version": 1,
        "engine": "lualatex",
        "main": main_tex,
        "built": datetime.datetime.now().isoformat(timespec="seconds"),
        "specs": specs,
        "calls": cache["calls"],
        "templates": cache["templates"],
        "varying": varying,
        "unwrapped": sorted(excluded),
        "stats": {
            "files": len(docs), "calls_wrapped": len(calls), "calls_printed": len(begun),
            "calls_cached": len(cache["calls"]), "templates": len(cache["templates"]),
            "varying": len(varying), "probe_runs": runs,
            "injected_lines": record["injected_lines"],
            "mismatched_lines": record["mismatched_lines"],
        },
    }
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, out_path)

    s = cache["stats"]
    print("%d files, %d calls wrapped, %d ran, %d distinct calls cached, %d templates, %d varying "
          "(not cached); %d probe run(s), %.0fs" % (s["files"], s["calls_wrapped"],
                                                    s["calls_printed"], s["calls_cached"],
                                                    s["templates"], s["varying"], runs,
                                                    time.time() - started))
    if record["mismatched_lines"]:
        print("lines that changed while the probe ran (not probed): %d" % len(record["mismatched_lines"]))
    print("cache: " + out_path)

    status = 0
    if a.compare_pdf:
        ours, theirs = pdf_text(probe_pdf), pdf_text(os.path.abspath(a.compare_pdf))
        if ours == theirs:
            print("probe PDF text is identical to %s (%d lines)" % (a.compare_pdf, len(theirs)))
        else:
            status = 1
            diff = list(difflib.unified_diff(theirs, ours, "paper", "probe", lineterm="", n=0))
            print("probe PDF text differs from %s; first differences:" % a.compare_pdf)
            print("\n".join(diff[:40]))
    if a.keep:
        print("temporary folder kept: " + work)
    else:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(status)


if __name__ == "__main__":
    main()
