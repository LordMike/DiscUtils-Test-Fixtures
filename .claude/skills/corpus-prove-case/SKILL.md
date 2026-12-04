---
name: corpus-prove-case
description: Take one filesystem test case from hypothesis to proven by writing its trigger and its proof and running them against the real driver on a scratch image. Use this whenever a catalog case needs a trigger script, a proof assertion, or verification that a feature really appears on disk in the intended form - for example "prove EXT4-EXTENTS-003", "make the driver produce an htree directory", "check that this file is actually stored inline", or when cases in the catalog are still in status hypothesis.
---

# Prove one case

A case in the catalog is a claim: the driver can produce this structure, and here is how to recognise it. This skill tests the claim
on a real image. It is where most surprises turn up, because drivers have thresholds and defaults that documentation does not mention.

Read [../_shared/conventions.md](../_shared/conventions.md) for the trigger and proof contracts and the orchestrator and worker roles
(section 0), and [../_shared/environments.md](../_shared/environments.md) for how to run the driver.

## Workers

The loop below is one worker's job: **one worker per case**. Cases are independent, so run them in parallel, up to the limit in the
conventions.

Proving is the first half of Phase 2. It starts from the Phase 1 catalog and ends when
`python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl --proved` reports nothing: no case left in `hypothesis`, and
every proven or untriggerable case has `producible_by`.

Before the first case, dispatch one worker to set up the environment as [environments.md](../_shared/environments.md) describes:
the pinned format tools and the driver hosts closest to the pinned version, as scripts in `tools/corpus/<fs>/env/`. Do not ask the
user to pick a single route; pick per case, closest to the pinned driver.

When this skill is loaded to prove many cases, you are the orchestrator. Select the `hypothesis` cases, write one brief per case (the
case record, its citation, the pinned versions, the environment to use, the attempt limit), and dispatch. Each worker writes its
scripts, its evidence folder and `work/prove/<CASE-ID>.json` with the outcome; a script merges the outcomes into `cases.jsonl`. You do
not write triggers or proofs, build scratch images or read dumps yourself.

A worker that is given one case runs the loop directly.

## The loop

1. **Read the case** and open its cited source. Understand what on-disk form is being claimed, and what the nearest form without it
   looks like.
2. **Write the trigger**, `tools/corpus/<fs>/triggers/<CASE-ID>.sh`. It creates `subject` (has the case) and, wherever meaningful,
   `control` (the nearest object that does not).
3. **Write the proof**, `tools/corpus/<fs>/proofs/<CASE-ID>.sh`. Base it on the offline dumper's output for the structure in question,
   not on side effects. "The directory has 5,000 entries" is not proof of an htree; the dumper saying the index flag is set and
   printing the tree is.
4. **Build a scratch image**: fresh, small, formatted with the options in the case's `requires`. Mount, run the trigger, unmount.
5. **Run the proof** on `subject` and on `control`.
6. **If `subject` fails:** dump the object and read what the driver actually did. Adjust the trigger (cross the threshold further,
   change the order of operations, add a sync, change a format option) and return to step 4 with a new scratch image.
   **If `control` passes:** the proof is too loose. Tighten it.
7. **Stop** when `subject` exits 0 and `control` exits 1, or after five attempts.

Keep each attempt's trigger, dump and proof output in `catalog/<fs>/evidence/<CASE-ID>/attempt-<n>/`.

## Why the control matters

A proof that greps for a line every object has will pass on everything and prove nothing. Running it against a deliberately ordinary
object is the cheapest way to find that out. If no meaningful control exists (a volume-wide state, say), prove against a second
scratch image built without the trigger.

## Outcomes

Every outcome records the driver version, tools version and route actually used, and sets `producible_by`.

**Proven.** Set `status: proven`, point `trigger` and `proof` at the scripts, and fill in anything the run taught you: the real
threshold, a format option that turned out to be required (`requires`), a feature that prevents it (`excludes`).

**Could not trigger.** Set `status: could-not-trigger` and say in `notes` what was tried and what the driver did each time. This is a
useful result: it may mean the format allows something the current driver never writes, which is a lead for `corpus-version-survey`
(an older driver might). Do not keep trying variations past the attempt limit without a new idea.

**The case was wrong.** If the source, read again, does not support the case, retire it with the reason. If the run revealed a form
nobody had listed, add it as a new `hypothesis` case; do not bend the current one to fit.

## Do not

- Do not edit the image's bytes to make the case appear. If official means cannot reach it, that is `could-not-trigger`, and a person
  decides whether a hand-edited image is acceptable.
- Do not mark a case proven on the strength of the trigger having run without error. Only the proof's exit codes count.
- Do not write expected values (sizes, block numbers, hashes) into the proof. Assert on structure: flags, depths, counts relative to
  thresholds, presence of a record.

## Report

One line per case: ID, outcome, attempts used, and the one thing learned that was not in the catalog before.
