#!/usr/bin/env python3
"""A LaTeX source file read as the text a reader sees, with a map back to the source.

Shared by scripts/tex_cache.py (which learns, from one probe build, what each macro call printed)
and hooks/mechanical_check.py (which greps the lines an edit changed). Neither ever runs a regex
over LaTeX: the source is parsed with pylatexenc, and the rule patterns run on the rendered text.

Parsing
  pylatexenc knows the arguments of common LaTeX macros. Macros the paper defines with
  \\newcommand, \\renewcommand, \\providecommand, \\DeclareRobustCommand or \\NewDocumentCommand
  (and its siblings) get their argument counts from those definitions (`find_specs`). Any other
  macro it does not know takes the brace groups that follow it directly as its arguments, so a
  call is never cut in half.

Rendering (`render`)
  Plain text keeps its characters; ~ becomes a space, -- an en dash, --- an em dash, `` and ''
  curly quotes, \\% and the other escapes their character, \\, and the other spacing commands a
  space. Comments, the preamble and verbatim environments are left out, and math becomes "?".
  A macro call is replaced by, in order:
    1. its macro's template, if every call of that macro in the build printed the same of its
       arguments (the cache's `templates`, e.g. \\emph prints argument 1); text the macro adds
       around them ("Fig. 3.", a section number) is left out, and the arguments keep their own
       source positions;
    2. what the probe build saw that exact call print (the cache's `calls`, keyed by the call as
       written, arguments included);
    3. "?", and the call is listed as unresolved.
  A typed ' and ` read as the closing and opening quotes TeX prints for them.
  Every output character remembers the source span it came from, so a match in the rendered text
  maps back to the characters of the .tex that produced it.

Needs pylatexenc (pip install pylatexenc).
"""
import bisect
import re

from pylatexenc.latexwalker import (LatexCharsNode, LatexCommentNode, LatexEnvironmentNode,
                                    LatexGroupNode, LatexMacroNode, LatexMathNode,
                                    LatexSpecialsNode, LatexWalker, get_default_latex_context_db)
from pylatexenc.macrospec import MacroSpec

DEFINERS = {"newcommand", "renewcommand", "providecommand", "DeclareRobustCommand"}
DOC_DEFINERS = {"NewDocumentCommand", "RenewDocumentCommand", "ProvideDocumentCommand",
                "DeclareDocumentCommand", "NewExpandableDocumentCommand"}
XPARSE_ARGS = {"m": "{", "o": "[", "O": "[", "s": "*"}  # other xparse argument types: unknown

# Never wrapped by the probe: they must come first in a table cell or row, end a row, start a list
# item, or read a file whose text then belongs to them.
NEVER_WRAP = {"begin", "end", "item", "\\", "par", "newline", "linebreak", "pagebreak", "newpage",
              "clearpage", "cleardoublepage", "hline", "cline", "toprule", "midrule", "bottomrule",
              "cmidrule", "addlinespace", "specialrule", "multicolumn", "multirow", "noalign",
              "omit", "span", "cr", "tabularnewline", "input", "include", "includeonly",
              "subfile", "documentclass", "usepackage", "verb", "verb*", "maketitle",
              "bibliography", "printbibliography"}   # the reference list is not the paper's prose
# What a reader sees for the macros never wrapped, and for escapes and spacing.
BUILTIN = {"item": " ", "\\": " ", "par": " ", "newline": " ", "linebreak": " ",
           "%": "%", "&": "&", "#": "#", "_": "_", "$": "$", "{": "{", "}": "}",
           ",": " ", ";": " ", ":": " ", " ": " ", "quad": " ", "qquad": " ", "enspace": " ",
           "thinspace": " ", "!": "", "/": "", "-": ""}
SPECIALS = {"--": "–", "---": "—", "``": "“", "''": "”", "~": " ", "&": " ",
            "!`": "¡", "?`": "¿"}
SKIP_ENVS = {"verbatim", "verbatim*", "Verbatim", "lstlisting", "minted", "comment"}

PLACEHOLDER = "?"

CACHE = "build/tex-printed.json"   # where tex_cache.py's cache is read from, relative to the project


def load_cache(project):
    """The project's macro cache (tex_cache.py), or {} when there is none."""
    import json
    import os
    path = os.path.join(str(project), CACHE)
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


LIGATURES = (("---", "—"), ("--", "–"), ("``", "“"), ("''", "”"),
             ("'", "’"), ("`", "‘"), (" ", " "))


def normalize(text):
    """The form in which printed text is stored and compared: TeX's input ligatures as the
    characters they print (a typed ' prints as a closing quote), and every run of whitespace as
    one space."""
    for a, b in LIGATURES:
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def make_db(specs):
    db = get_default_latex_context_db()
    macros = [MacroSpec(n, "*{[[{") for n in DEFINERS] + [MacroSpec(n, "{{{") for n in DOC_DEFINERS]
    macros += [MacroSpec(name, argspec) for name, argspec in (specs or {}).items()]
    db.add_context_category("paper-writing", macros=macros, prepend=True)
    return db


class Call:
    """One macro call in the source. `end` is where its last argument ends; `stop` is where the
    probe puts its end marker (after the spaces a control word swallows, see tex_cache.py)."""

    def __init__(self, node, args, end, text):
        self.node = node
        self.name = node.macroname
        self.pos = node.pos
        self.args = args                       # [list of nodes or None], one per argument
        self.end = end
        self.key = re.sub(r"\s+", " ", text[self.pos:end]).strip()   # the call as written
        self.parent = None
        self.children = []
        self.id = None


class Document:
    """A parsed .tex file: its text, nodes, the start of its body and every macro call in it."""

    def __init__(self, text, specs=None):
        self.text = text
        self.known = make_db(specs)
        walker = LatexWalker(text, latex_context=self.known, tolerant_parsing=True)
        self.nodes, _, _ = walker.get_latex_nodes()
        self.body, self.body_start = self.nodes, 0
        for n in self.nodes:
            if isinstance(n, LatexEnvironmentNode) and n.environmentname == "document":
                self.body, self.body_start = n.nodelist, n.pos
                break
        self.has_document_env = self.body is not self.nodes
        self.line_starts = [0] + [m.end() for m in re.finditer(r"\n", text)]
        self.calls = []
        self._collect(self.body, None)

    def line_of(self, pos):
        return bisect.bisect_right(self.line_starts, pos)        # 1-based

    def known_macro(self, name):
        return self.known.get_macro_spec(name) is not None

    # -- macro calls, with arguments for macros pylatexenc does not know

    def macro_args(self, nodelist, i):
        """(args, end, next index) for the macro node at nodelist[i]."""
        node = nodelist[i]
        argd = node.nodeargd
        if argd is not None and argd.argnlist and any(a is not None for a in argd.argnlist):
            args = [None if a is None else (a.nodelist if isinstance(a, LatexGroupNode) else [a])
                    for a in argd.argnlist]
            ends = [a.pos + a.len for a in argd.argnlist if a is not None]
            return args, max(ends), i + 1
        end = node.pos + node.len
        args, j = [], i + 1
        if not self.known_macro(node.macroname) and node.macroname.isalpha():
            # an unknown macro takes the brace groups that follow it directly
            while j < len(nodelist):
                nxt = nodelist[j]
                if (isinstance(nxt, LatexGroupNode) and nxt.delimiters == ("{", "}")
                        and nxt.pos == end):
                    args.append(nxt.nodelist)
                    end = nxt.pos + nxt.len
                    j += 1
                else:
                    break
        if not args:
            end = node.pos + node.len - len(node.macro_post_space or "")
        return args, end, j

    def _collect(self, nodelist, parent):
        i = 0
        while i < len(nodelist or []):
            node = nodelist[i]
            if isinstance(node, LatexMacroNode):
                args, end, j = self.macro_args(nodelist, i)
                call = Call(node, args, end, self.text)
                call.parent = parent
                call.id = len(self.calls)
                self.calls.append(call)
                if parent is not None:
                    parent.children.append(call)
                node._pw_call = call
                for a in args:
                    if a:
                        self._collect(a, call)
                i = j
                continue
            if isinstance(node, LatexGroupNode):
                self._collect(node.nodelist, parent)
            elif isinstance(node, LatexEnvironmentNode) and node.environmentname not in SKIP_ENVS:
                self._collect(node.nodelist, parent)
            i += 1


def find_specs(doc):
    """Argument specs of the macros a document defines: {name: pylatexenc argspec}."""
    specs = {}

    def name_of(arg):
        nodes = arg.nodelist if isinstance(arg, LatexGroupNode) else [arg]
        for n in nodes:
            if isinstance(n, LatexMacroNode):
                return n.macroname
        return None

    def walk(nodelist):
        for n in nodelist or []:
            if isinstance(n, LatexMacroNode) and n.nodeargd and n.nodeargd.argnlist:
                a = n.nodeargd.argnlist
                if n.macroname in DEFINERS and len(a) >= 4 and a[1] is not None:
                    name = name_of(a[1])
                    count = 0
                    if a[2] is not None:
                        digits = "".join(c.chars for c in a[2].nodelist
                                         if isinstance(c, LatexCharsNode)).strip()
                        count = int(digits) if digits.isdigit() else 0
                    if name and count:
                        specs[name] = ("[" + "{" * (count - 1)) if a[3] is not None else "{" * count
                    elif name:
                        specs[name] = ""
                elif n.macroname in DOC_DEFINERS and len(a) >= 2 and a[0] is not None:
                    name = name_of(a[0])
                    letters = "".join(c.chars for c in (a[1].nodelist if a[1] is not None else [])
                                      if isinstance(c, LatexCharsNode))
                    spec = ""
                    for ch in re.sub(r"\{[^}]*\}", "", letters).replace(" ", ""):
                        if ch not in XPARSE_ARGS:
                            spec = None
                            break
                        spec += XPARSE_ARGS[ch]
                    if name and spec is not None:
                        specs[name] = spec
            for child in (getattr(n, "nodelist", None),):
                if child:
                    walk(child)

    walk(doc.nodes)
    return specs


# -- rendering

class Rendered:
    """The rendered text as a list of (text, source start, source end) pieces."""

    def __init__(self, doc):
        self.doc = doc
        self.pieces = []
        self.unresolved = []       # calls that rendered as PLACEHOLDER

    def add(self, text, start, end):
        if text:
            self.pieces.append((text, start, end))

    def lines(self):
        """{line number: (text, [(source start, source end) per character])}, a piece belonging
        to the line its source starts on."""
        out = {}
        for text, start, end in self.pieces:
            line = self.doc.line_of(start)
            chars, spans = out.setdefault(line, ([], []))
            for ch in text:
                chars.append(ch)
                spans.append((start, end))
        return {k: ("".join(c), s) for k, (c, s) in out.items()}


def render(doc, cache=None, nodes=None):
    """The document body (or the given nodes) as Rendered text."""
    cache = cache or {}
    calls = cache.get("calls") or {}
    templates = cache.get("templates") or {}
    out = Rendered(doc)

    single = {"\n": " ", "\t": " ", "\r": " ", "'": "’", "`": "‘"}

    def chars(node):
        for k, ch in enumerate(node.chars):
            out.add(single.get(ch, ch), node.pos + k, node.pos + k + 1)

    def walk(nodelist):
        i = 0
        while i < len(nodelist or []):
            node = nodelist[i]
            if isinstance(node, LatexCharsNode):
                chars(node)
            elif isinstance(node, LatexSpecialsNode):
                out.add(SPECIALS.get(node.specials_chars, node.specials_chars), node.pos,
                        node.pos + node.len)
            elif isinstance(node, LatexCommentNode):
                pass
            elif isinstance(node, LatexMathNode):
                out.add(PLACEHOLDER, node.pos, node.pos + node.len)
            elif isinstance(node, LatexGroupNode):
                walk(node.nodelist)
            elif isinstance(node, LatexEnvironmentNode):
                if node.environmentname not in SKIP_ENVS:
                    walk(node.nodelist)
            elif isinstance(node, LatexMacroNode):
                call = getattr(node, "_pw_call", None)
                if call is None:                        # outside the body
                    i += 1
                    continue
                call_out(call)
                i += 1
                while i < len(nodelist) and nodelist[i].pos < call.end:
                    i += 1                              # the groups the call took as arguments
                continue
            i += 1

    def call_out(call):
        if call.name in BUILTIN:
            out.add(BUILTIN[call.name], call.pos, call.end)
        elif call.name in templates:
            # before the exact text: the arguments keep their own positions, so a match inside
            # a caption is shown on its own line and not as the whole call
            for part in templates[call.name]:
                k = part["arg"]
                if k < len(call.args) and call.args[k]:
                    walk(call.args[k])
        elif call.key in calls:
            out.add(calls[call.key], call.pos, call.end)
        elif call.name in NEVER_WRAP:
            pass
        else:
            out.add(PLACEHOLDER, call.pos, call.end)
            out.unresolved.append(call)

    walk(doc.body if nodes is None else nodes)
    return out


def render_nodes_text(doc, nodes, cache):
    """(normalized text, unresolved calls) for a list of nodes, e.g. one argument of a call."""
    r = render(doc, cache, nodes)
    return normalize("".join(t for t, _, _ in r.pieces)), r.unresolved
