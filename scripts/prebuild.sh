#!/bin/sh
# What the paper-writing plugin needs done before a paper's build. A paper's build script calls it
# first, with the same arguments as postbuild.sh:
#
#   sh prebuild.sh --main paper/source/main.tex --build-dir build [--pdf build/pdf/main.pdf] [--lualatex PATH]
#
# Nothing to do yet; it exists so steps can be added here without changing each paper's build.
# Exits non-zero when a step fails; the build script decides whether that stops the build.
while [ $# -gt 0 ]; do
  case "$1" in
    --main|--build-dir|--pdf|--lualatex) shift 2 ;;
    *) echo "prebuild.sh: unknown argument '$1'" >&2; exit 2 ;;
  esac
done
