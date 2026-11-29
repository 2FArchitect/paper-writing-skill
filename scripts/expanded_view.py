#!/usr/bin/env python3
"""Build the skill's files with their @path include lines expanded, and print the folder's path.

Usage: expanded_view.py [DATA_DIR]

The skill's Markdown files hold include lines (scripts/expand_includes.py) that Claude Code does not
expand when Claude reads a file, so the skill is read from a copy in which they are expanded:
DATA_DIR/expanded/ holds every Markdown file of the skill expanded, at the same relative path, and a
symlink to every other file. DATA_DIR is the plugin's data folder (${CLAUDE_PLUGIN_DATA}, which
SKILL.md passes: Claude Code substitutes it in a skill's text but does not export it to the skill's
commands); when it is empty, ~/.local/state/paper-writing-skill/ is used.

The copy records a signature of every source file's path, size and modification time. When a source
file changes, the copy is built again in a new folder that then replaces the old one whole, so files
the skill no longer has are gone with it.

Exit status 0 with the folder's path on stdout; 1 with the reason on stdout (mode_files.sh shows it).
"""
import hashlib
import os
import shutil
import sys

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill's folder
HERE = os.path.dirname(os.path.realpath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)

SKIP_DIRS = {".git", "__pycache__", os.path.join("hooks", "bash-guard", "tests")}
STAMP = ".signature"  # written last; holds the signature of the sources the copy was built from


def source_files():
    for dirpath, dirnames, filenames in os.walk(SKILL):
        rel_dir = os.path.relpath(dirpath, SKILL)
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SKIP_DIRS and os.path.normpath(os.path.join(rel_dir, d)) not in SKIP_DIRS)
        for name in sorted(filenames):
            yield os.path.normpath(os.path.join(rel_dir, name))


def signature(files):
    h = hashlib.sha1(SKILL.encode())
    for rel in files:
        st = os.stat(os.path.join(SKILL, rel))
        h.update(f"\0{rel}\0{st.st_size}\0{st.st_mtime_ns}".encode())
    return h.hexdigest()


def read_stamp(folder):
    try:
        with open(os.path.join(folder, STAMP), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def build(files, out, sig):
    from expand_includes import expand
    for rel in files:
        src, dst = os.path.join(SKILL, rel), os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if rel.endswith(".md"):
            text = expand(src)  # exits (SystemExit) on a missing include or a cycle
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        else:
            os.symlink(src, dst)
    with open(os.path.join(out, STAMP), "w", encoding="utf-8") as f:
        f.write(sig + "\n")


def main():
    data = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else os.path.join(
        os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "paper-writing-skill")
    out = os.path.join(data, "expanded")
    files = list(source_files())
    sig = signature(files)
    if read_stamp(out) != sig:
        os.makedirs(data, exist_ok=True)
        tmp = os.path.join(data, f".expanded-new-{os.getpid()}")
        old = os.path.join(data, f".expanded-old-{os.getpid()}")
        try:
            build(files, tmp, sig)
        except SystemExit as e:  # expand_includes reports errors with sys.exit(message)
            shutil.rmtree(tmp, ignore_errors=True)
            print(f"expanding the skill's include lines failed: {e.code}")
            return 1
        except ImportError:
            shutil.rmtree(tmp, ignore_errors=True)
            print("expanding the skill's include lines needs PyYAML: python3 -m pip install --user pyyaml")
            return 1
        # Replace the old copy whole. If another session put a new copy in place meanwhile, keep that one.
        if os.path.isdir(out):
            try:
                os.rename(out, old)
            except OSError:
                pass
        try:
            os.rename(tmp, out)
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
        if read_stamp(out) is None:
            print(f"could not put the expanded copy in place at {out}")
            return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
