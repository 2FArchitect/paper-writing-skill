#!/usr/bin/env bash
# Print the files a /paper-writing session must read, in order.
#
# Usage (from SKILL.md, run by Claude Code while the skill loads):
#   mode_files.sh <data dir> <project dir> [mode] [step words...]
#
# <data dir> is the plugin's data folder (${CLAUDE_PLUGIN_DATA}; may be empty, see expanded_view.py).
# The skill's files are read from a copy with their include lines expanded (scripts/expanded_view.py
# builds it and prints its path); this script says so before the list.
# Only files that exist are listed: the skill's files (modes/ in that copy) and the paper's own
# additions (<project dir>/.paper-writing/). For draft and rewrite the step is a section name; a
# common other name (results, method, ...) also finds the file for that kind of section.
# A project without .paper-writing/bash-guard.json gets a default one (DEFAULT_PROTECTED below).
# Always exits 0: a failing command would stop the whole skill from loading.
# Plain bash 3.2 (the macOS default): no associative arrays.

SKILL="$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)"
MODES_DIR="$SKILL/modes"  # replaced by the expanded copy's modes/ in main
MODES="story brainstorm architecture draft rewrite integrate compress submit-check critique respond figure loop"

slug() { printf '%s' "$*" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//'; }

kind_of() {  # other names for the kinds of section the skill has files for
  case "$1" in
    intro|introduction) echo intro ;;
    design|method|methods|methodology|approach|system) echo design ;;
    evaluation|results|experiments|findings) echo evaluation ;;
    related-work|prior-work|background-and-related-work) echo related-work ;;
    *) echo "$1" ;;
  esac
}

# bash-guard (hooks/bash-guard/) protects nothing until a project lists its protected paths. Paths
# are relative to the .paper-writing folder; a path that does not exist protects nothing.
DEFAULT_PROTECTED='"../paper", "../paper-data"'

default_bash_guard() {  # $1: project dir
  local config="$1/.paper-writing/bash-guard.json"
  { [ -n "$1" ] && [ -d "$1" ] && [ ! -e "$config" ]; } || return
  mkdir -p "$1/.paper-writing" 2>/dev/null && printf '{"protected": [%s]}\n' "$DEFAULT_PROTECTED" > "$config" || return
  echo "Created \`$config\` with bash-guard's default protected paths, \`paper/\` and \`paper-data/\`: Bash commands may not modify files there (edit them with the Edit and Write tools). Tell the user, and that they can change the list in that file (\`hooks/bash-guard/README.md\` in this skill); an empty list protects nothing."
  echo
}

main() {
  if [ $# -lt 2 ]; then echo "(mode_files.sh was called without a data folder and a project folder)"; return; fi
  local data="$1"; shift
  default_bash_guard "$1"
  local view
  if view="$(python3 "$SKILL/scripts/expanded_view.py" "$data" 2>&1)"; then
    MODES_DIR="$view/modes"
    echo "This skill's files, with their include lines expanded, are in \`$view\`. Read the skill's files (modes/, faq/, author_profile/, writing_checklists/, ...) from there; the skill's base directory holds the sources, whose \`@\` include lines are not expanded."
    echo
  else
    echo "The skill's files could not be prepared: $view. Tell the user; the files listed below still hold unexpanded \`@\` include lines."
    echo
  fi
  local project="$1/.paper-writing"; shift
  local mode step; mode="$(slug "$1")"; shift 2>/dev/null; step="$(slug "$*")"

  if [ -z "$mode" ]; then
    echo "No mode was given. Pick one from the table below if the user's request makes it obvious, or ask the user; then invoke this skill again as \`/paper-writing <mode> [step]\`."
    return
  fi
  case " $MODES " in *" $mode "*) ;; *)
    echo "Unknown mode \`$mode\`. Modes: $MODES. Ask the user which one they meant, then invoke this skill again with it."
    return ;; esac
  if { [ "$mode" = draft ] || [ "$mode" = rewrite ]; } && [ -z "$step" ]; then
    echo "\`$mode\` needs a section, for example \`/paper-writing $mode intro\`. Ask the user which section, then invoke this skill again with it."
    return
  fi
  if [ "$mode" = figure ]; then case "$step" in spec|generate|critique) ;; *)
    echo "\`figure\` needs a step: \`spec\`, \`generate\` or \`critique\`. Ask the user which one, then invoke this skill again with it."
    return ;; esac
  fi

  # Names for the step-specific files: the section's own name first, then its kind if different.
  local names="$step" kind
  if [ "$mode" = draft ] || [ "$mode" = rewrite ]; then
    kind="$(kind_of "$step")"; [ "$kind" != "$step" ] && names="$step $kind"
  fi

  local bases="$mode"; [ "$mode" = rewrite ] && bases="draft rewrite"
  local list="$project/global.md" first=1 base n
  for base in $bases; do
    list="$list
$MODES_DIR/$base.md
$project/$base.md"
    if [ "$first" = 1 ]; then case "$base" in draft|architecture) list="$list
$project/venue.md" ;; esac; fi
    first=0
    for n in $names; do list="$list
$MODES_DIR/$base-$n.md"; done        # the skill's section files first,
    for n in $names; do list="$list
$project/$base-$n.md"; done          # then the paper's
  done

  echo "Mode \`$mode\`${step:+, step \`$step\`}. Read these files with the Read tool, in full, in this order:"
  echo
  local i=0 seen="|" f
  while IFS= read -r f; do
    [ -f "$f" ] || continue
    case "$seen" in *"|$f|"*) continue ;; esac
    seen="$seen$f|"; i=$((i + 1)); echo "$i. \`$f\`"
  done <<EOF
$list
EOF

  # A section with no file of its own gets only the general instructions; say so, so that a
  # misspelled or mis-split section name does not fall back silently.
  if [ "$mode" = draft ] || [ "$mode" = rewrite ]; then
    local found=0
    for base in $bases; do for n in $names; do
      { [ -f "$MODES_DIR/$base-$n.md" ] || [ -f "$project/$base-$n.md" ]; } && found=1
    done; done
    if [ "$found" = 0 ]; then
      echo
      echo "No section file exists for \`$step\`, so only the general \`$mode\` instructions above apply. Section files exist for: intro (introduction); design (method, methods, methodology, approach, system); evaluation (results, experiments, findings); related-work (prior-work, background-and-related-work). If \`$step\` was meant to be one of those, invoke this skill again with that name."
    fi
  fi
}

main "$@"
exit 0
