#!/bin/sh
# What the paper-writing plugin needs done after a paper's build. A paper's build script calls it
# last, once the PDF is built (prebuild.sh takes the same arguments and runs first):
#
#   sh postbuild.sh --main paper/source/main.tex --build-dir build [--pdf build/pdf/main.pdf] [--lualatex PATH]
#
#   --main       the paper's main .tex
#   --build-dir  the folder holding the build's .aux and .bbl
#   --pdf        the built PDF (default: <build dir>/<main's name>.pdf)
#   --lualatex   the LuaLaTeX the paper is built with (default: PATH, then $TEXBIN)
#
# Steps:
#   1. the macro cache, <build dir>/tex-printed.json (tex_cache.py): what each macro call printed,
#      read by hooks/mechanical_check.py and scripts/review.py. --pdf is passed as --compare-pdf
#      when the file exists.
# Every step runs even if an earlier one fails; exits 1 when any failed. The build script decides
# whether that stops the build.
HERE=$(cd "$(dirname "$0")" && pwd)
MAIN="" BUILD_DIR="" PDF="" LUALATEX=""
while [ $# -gt 0 ]; do
  case "$1" in
    --main) MAIN="$2"; shift 2 ;;
    --build-dir) BUILD_DIR="$2"; shift 2 ;;
    --pdf) PDF="$2"; shift 2 ;;
    --lualatex) LUALATEX="$2"; shift 2 ;;
    *) echo "postbuild.sh: unknown argument '$1'" >&2; exit 2 ;;
  esac
done
if [ -z "$MAIN" ] || [ -z "$BUILD_DIR" ]; then
  echo "postbuild.sh: give --main and --build-dir" >&2; exit 2
fi
[ -n "$PDF" ] || PDF="$BUILD_DIR/$(basename "$MAIN" .tex).pdf"
FAILED=""

echo "postbuild: macro cache (tex_cache.py)"
set -- --main "$MAIN" --build-dir "$BUILD_DIR"
[ -f "$PDF" ] && set -- "$@" --compare-pdf "$PDF"
[ -n "$LUALATEX" ] && set -- "$@" --lualatex "$LUALATEX"
python3 "$HERE/tex_cache.py" "$@" || FAILED="$FAILED macro-cache"

if [ -n "$FAILED" ]; then
  echo "postbuild: failed:$FAILED" >&2
  exit 1
fi
