# Venue analysis: how the venue's articles write, as files the author reads

`scripts/samples.py` turns each published article in `style-examples/` into files the drafting session reads
instead of the whole article: for each section, the section's text followed by a few lines of analysis;
and one file of analysis for the article as a whole. Two agents: one per section (`agents/samples-section.md`),
and one per article (`agents/samples-article.md`) that merges what holds across sections, notes where one
section departs, writes what only the whole article shows, and finally picks the few lines a writer needs.
Each is asked one step at a time; the script checks every reply before the next step and keeps an
append-only log, so a run can be stopped and continued.

Adding an article is one command:

```bash
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --all
```

It runs every long section, then the article agent, then writes the files under
`<paper>/.paper-writing/samples/<article>/out/`: `<article>.analysis.md` for the article, and
`<article>.<NN>-<slug>.analysis.md` per section. The full observation lists stay in
`sections/<NN>-<slug>/observations.md` and the article agent's records in `article/step-*.md`.

The venue profile and venue rules (`--profile`, `agents/samples-profile.md`, `venue/profile-*`) are parked and
not part of the workflow; see TODO.md.

Files here:

- `section-steps.yml`, `article-steps.yml`: the steps, one question each, with what the script checks.
- `section-examples.md`, `article-examples.md`: the good and bad examples inserted
  where a step says `{{examples}}`, under a `## <step id>` heading per step. Edit these to change what
  the agents are shown; the agent definitions hold only the standing instructions.

Running one article step by step, from the skill checkout:

```bash
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --list
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --section 6 --model opus
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --section all --model opus
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --lead --model opus
python3 scripts/samples.py --project /path/to/paper --article style-examples/X.md --assemble
```

A run asks every remaining step in one session, as the review script does. For testing, `--one-step`
asks the next step and stops; the next call resumes the same session for the step after. `--effort`
defaults to `high` and `--model` to `opus`; the whole analysis is run once per venue, so the cost is accepted for the quality. `--dry-run` prints what would be sent. `--skip-short` leaves out
sections under 150 words (competing interests, acknowledgments); by default every section is read.
`--lead` and `--assemble` need every long section's observations unless `--partial`, which lets the
merge run on the sections done so far. `--profile --kind evaluation` builds one kind's profile only. The
profile agent may read an article's section file (its text and observations) when another article's
observations are silent on a choice; its departure records say whether it did (`checked="yes"`), and the
log counts its tool calls. Everything lands under `<paper>/.paper-writing/samples/<article>/`:
the logs and saved replies, and after `--assemble` the `out/` files: one for the article's observations,
and one per section holding the section's text followed by its observations.

Checks the script runs on every reply, each sent back once for correction before the run stops: at least
the step's minimum number of items; every quotation found word for word in the text (link URLs and
math wrappers are stripped from both sides first); no numbered section references and no counts outside
quotations; for the article agent, the record syntax and every observation ID it names.
