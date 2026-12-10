<!-- noise -->
The passage below is random text, put here only to vary where you start. It has nothing to do with your task: do not use it, quote
it or mention it.

> {noise}

<!-- /noise -->
# Audit {auditor}, wave {wave}: find what the {fs} catalog gets wrong

Your name for this task is {name}. You are {lens}.

You are attacking a conformance catalog for the {fs} disk format: `catalog/{fs}/` (cases, invariants, writer recipes, version ledger,
variation table), built from the sources in `catalog/{fs}/sources.json` under the rules in `catalog/{fs}/rules.md`. The words are
explained in `.claude/skills/_shared/glossary.md`; the record is described in `.claude/skills/_shared/conventions.md` section 3. The
catalog is assumed correct. Your job is to prove it wrong. Report **only** what is wrong or missing; do not report what is right.

{kind_rules}

{assignment}

{order}

## What counts

A finding must change a test: a wrong or missing offset, size, value, flag, limit, version, writer, option, build step, placement
(case or invariant), or expected reader or checker behaviour; a build that cannot produce the form; a form a reader can meet that
no record covers. Wording, style, missing history and pointer cosmetics do not count. When the sources do not settle a question,
it is not a finding.

Where the catalog is a container format defined by a specification: if the specification says nothing about something and the catalog
fills the gap, that is not a finding. If the catalog says the specification requires something it does not, report it as `silent`.

## Evidence

Every finding quotes the source. Copy the quote verbatim from the file, one contiguous excerpt of at most 300 characters, with no
ellipsis, and give its lines. For `wrong`, also copy verbatim the text of the record you dispute. A script checks both quotes before
anyone reads your finding; a finding with a quote that is not at the cited lines is thrown away.

## Output, in `{folder}`

`findings.jsonl`, one JSON object per line, written as you go:

- wrong: `{"kind": "wrong", "record": "<ID>", "field": "<field, e.g. build[1].how>", "catalog_says": "<verbatim from the record>",
  "source": "<tree>:<path>:<line>[-<line>]", "quote": "<verbatim from the source>", "problem": "<what is wrong, one or two
  sentences>", "test_impact": "<what a test built from the record would get wrong>"}`
- missing: `{"kind": "missing", "record": "<nearest related ID or null>", "source": "...", "quote": "...", "problem": "<the form,
  value or behaviour no record covers>", "test_impact": "..."}`
- silent: `{"kind": "silent", "record": "<ID>", "source": "...", "quote": "...", "problem": "<what the record claims the
  specification says, and what it really says>"}`

`<tree>` is the source's `name` in sources.json (for example `linux`, `e2fsprogs`, `ms-vhdx`); `<path>` is relative to that source's
root. Files are under the source cache named in your material.

`examined.tsv`, one line per thing you examined, whether or not you found anything: `<what><TAB><where>`, for example
`function ext4_fill_super<TAB>linux:fs/ext4/super.c:4321` or `record<TAB>EXT4-SB-048`. This is how the run knows what has been
attacked; it carries no verdicts.

Work only in `{folder}`; change nothing else and commit nothing. Use subagents only for bounded lookups and check what they return.
When done, write an empty `DONE` file in your folder and reply with two lines: how many findings of each kind, and how much of your
material you examined.
