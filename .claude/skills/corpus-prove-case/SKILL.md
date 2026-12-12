---
name: corpus-prove-case
description: Phase 2, the building part of the conformance corpus - take one case from hypothesis to proven by building it with the official programs on a scratch image, writing its trigger and proof, and observing what the official reader and checker do with it. Use this whenever a catalog case needs a trigger script, a proof assertion, or verification that a feature really appears on disk in the intended form - for example "prove EXT4-EXTENTS-003", "make the driver produce an htree directory", "check that this file is actually stored inline", or when cases in the catalog are still in status hypothesis.
---

# Prove one case

A case in the catalog is a discovered scenario with a build recipe. This skill is the building part of the corpus (Phase 2): it
builds the scenario on a running system, proves it is on disk, and observes what the reference reader and checker do. That
observation is where the corpus's facts are established; Phase 1's reading is a lead. It is where most surprises turn up, because
drivers have thresholds and defaults that documentation does not mention.

Read [../_shared/conventions.md](../_shared/conventions.md) for the trigger and proof contracts and the orchestrator and worker roles
(section 0), [../_shared/record-format.md](../_shared/record-format.md) for the record (section 2), its build routes and field
edits (sections 4 and 5), the expected-result words and their tests (section 7) and what this phase builds and observes
(section 10), and [../_shared/environments.md](../_shared/environments.md) for how to run the driver. The catalog's `rules.md`
section 3 pins the checker's repair command and its verdict mapping, section 4 the standard build host, section 5 the reference
kinds field edits use.

## Workers

The loop below is one worker's job: **one worker per case**. Cases are independent, so run them in parallel, up to the run plan's
`concurrency`.

Proving is the first half of Phase 2. It starts from the Phase 1 catalog and ends when
`python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl --proved` reports nothing: no case left in `hypothesis` or unbuilt `reader-only`, and
every proven or untriggerable case has `producible_by`.

Before the first case, dispatch one worker to set up the environment as [environments.md](../_shared/environments.md) describes:
the pinned format tools and the driver hosts closest to the pinned version, as scripts in `tools/corpus/<fs>/env/`. Do not ask the
user to pick a single route; pick per case, closest to the pinned driver.

When this skill is loaded to prove many cases, you are the orchestrator. Select the `hypothesis` cases, write one brief per case (the
case record with its `build` recipe and pointers, the pinned versions, the environment to use, the attempt limit), starting from
[../_shared/brief-template.md](../_shared/brief-template.md), and dispatch. Each worker writes its scripts, its evidence and
`.corpus-work/<fs>/prove/<CASE-ID>/out.json` with the outcome; a script unit runs `merge.py` to bring the outcomes into
`cases.jsonl`. You do not write
triggers or proofs, build scratch images or read dumps yourself.

After each batch, run the review pipeline (conventions section 0): the reviewer gets the case record, the proof's output on
`subject` and `control`, the dumps and the observed reader and checker results, and says whether they show the claimed form. A case
the review disputes goes to a fix unit for that case only; nothing is redone as a batch.

A `reader-only` case (no official writer produces it, the official driver reads it as valid) is proved by building the nearest form
an official writer does produce, making the field edit in its `build` (exact offsets from Phase 1) that turns it into the case, and
showing that the official driver mounts and reads it without error. `producible_by` is `format-tools-only` with the edit named.

A worker that is given one case runs the loop directly.

**How many routes** (record-format section 10). The loop runs on the case's default route (the first in `build`), always. Then
each further writer route is built once, with its own scratch image and the same proof, to confirm it reaches the form; a route
that does not is reported in `notes`, not kept as a route of the case (record-format section 4: every route reaches the form in
`scenario`). A field edit that locates its structure by a reference (record-format section 5) resolves it read-only on the built
base and records the resolved number in the trigger. An invariant's breaks are built the same way: every element of `break`, each
on a copy of its base, since each is a different broken state.

## The loop

1. **Read the case**: its `build` recipe, `requires`, `files`, `device`, and its pointers. Understand what on-disk form is being claimed, and what the nearest form without it
   looks like.
2. **Write the trigger**, `tools/corpus/<fs>/triggers/<CASE-ID>.sh`. It creates `subject` (has the case) and, wherever meaningful,
   `control` (the nearest object that does not).
3. **Write the proof**, `tools/corpus/<fs>/proofs/<CASE-ID>.sh`. Base it on the offline dumper's output for the structure in question,
   not on side effects. "The directory has 5,000 entries" is not proof of an htree; the dumper saying the index flag is set and
   printing the tree is.
4. **Build a scratch image**: fresh, small, formatted with the options in the case's `requires`, on the device geometry in `device`
   and with the files in `files`. Mount, run the trigger, unmount.
5. **Run the proof** on `subject` and on `control`.
6. **If `subject` fails:** dump the object and read what the driver actually did. Adjust the trigger (cross the threshold further,
   change the order of operations, add a sync, change a format option) and return to step 4 with a new scratch image.
   **If `control` passes:** the proof is too loose. Tighten it.
7. **Stop** when `subject` exits 0 and `control` exits 1, or after five attempts.
8. **Observe**, each on its own copy of the scratch image (record-format section 10):
   - the reference reader: mount or attach, read the subject, with the case's `reader_parameters` and `lookup` vectors;
   - the checker: **one repair run** with the command line `rules.md` section 3 pins (ext4 `e2fsck -f -y`), keeping its verdict
     (exit code or result) and its output; not a no-change run, which does not replay a log;
   - the logical manifest of the copy before and after that repair run (the mounted walker, corpus-describe).
   Turn them into words by the tests of record-format section 7: the reader word from the mount and read; the checker word from the
   verdict through `rules.md`'s mapping (clean `no-change`, problem left `report-only`, aborted `abort`; fixed is `fix-no-loss` when
   the two manifests are the same, `fix-discards-data` when they differ). Writes on a clean run (a log replay) go in
   `logical_effect`, not in the word. Record them in `expected.observed`, and set `confidence: observed`. Where they differ from
   Phase 1's `expected`, the observation wins; say so in `notes`. An observation that moves the form across the placement table
   (record-format section 8: the checker's verdict is not clean on a form no writer produces) goes to the orchestrator as a
   placement change, not into the record.

Keep each attempt's trigger, dump and proof output in `.corpus-work/<fs>/prove/<CASE-ID>/attempt-<n>/`. The committed result is the
trigger, the proof and the case record; the attempts are working material.

## Why the control matters

A proof that greps for a line every object has will pass on everything and prove nothing. Running it against a deliberately ordinary
object is the cheapest way to find that out. If no meaningful control exists (a volume-wide state, say), prove against a second
scratch image built without the trigger.

## Outcomes

Every outcome records the driver version, tools version and route actually used, the result of each further route built (count
built and confirmed), the checker command and verdict, and sets `producible_by`.

**Proven.** Set `status: proven`, point `trigger` and `proof` at the scripts, and fill in anything the run taught you: the real
threshold, a format option that turned out to be required (`requires`), a feature that prevents it (`excludes`).

**Could not trigger.** Set `status: could-not-trigger` and say in `notes` what was tried and what the driver did each time. This is a
useful result: it may mean the format allows something the current driver never writes, which is a lead for `corpus-version-survey`
(an older driver might). Do not keep trying variations past the attempt limit without a new idea.

**The case was wrong.** If the source, read again, does not support the case, retire it with the reason. If the run revealed a form
nobody had listed, add it as a new `hypothesis` case; do not bend the current one to fit.

## Do not

- Do not edit the image's bytes to make a case appear that an official writer is said to produce. If official means cannot reach it,
  that is `could-not-trigger`, and a person decides whether a hand-edited image is acceptable. Only `reader-only` cases and invariant
  breaks are made by a field edit, because no official writer produces them.
- Do not mark a case proven on the strength of the trigger having run without error. Only the proof's exit codes count.
- Do not write expected values (sizes, block numbers, hashes) into the proof. Assert on structure: flags, depths, counts relative to
  thresholds, presence of a record.

## Report

One line per case: ID, outcome, attempts used, routes built and confirmed (for an invariant: break elements built), and the one
thing learned that was not in the catalog before.

Then update `catalog/<fs>/README.md` (conventions section 1; rewrite, never append): cases proven and could-not-trigger under State,
what is still unbuilt under Known gaps, and remove from For the next phase what this batch has done.
