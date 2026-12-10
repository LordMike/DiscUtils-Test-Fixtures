---
name: corpus-audit
description: Adversarial audit of a disk format conformance catalog, the last step of Phase 1 - waves of independent auditors, each seeded with a different starting point, attack the catalog from the sources (source code, or the specification for formats like VHDX) and report only what is wrong or missing; a script checks their quotes, judges rule on what is left, confirmed findings become fix units, and waves continue until they stop finding anything. Also the sampled audit of one round of changes (an error rate with an interval). Use this whenever a catalog is about to get its "Current as of" line, after any round that changed many records, or when someone asks how we know the catalog is correct, wants it verified, reviewed, red-teamed, attacked or spot-checked, or asks for an error rate.
---

# Audit: attack the catalog until it stops breaking

Nobody can read a catalog of a thousand records and say it is right. This step gives the assurance a person can check instead: how
many independent attacks were made on it, from where, what they found, and how the finds fell away wave after wave. The catalog is
assumed correct; auditors look only for what is wrong or missing. Read [../_shared/conventions.md](../_shared/conventions.md) for
roles, layout and the record, and [../_shared/glossary.md](../_shared/glossary.md) for the words.

It runs in two modes:

| Mode | When | Answers |
|---|---|---|
| **Attack waves** | Last step of Phase 1, before the README's "Current as of" line; again after a rerun against new tags | What is wrong or missing, and how much is likely still missing |
| **Sampled audit** | After any round that changed more than about 50 records (a fix round, a merge, a cleanup) | The round's error rate, per kind of change, with a 95% interval |

## Where the truth comes from

Auditors check the catalog against the sources in `catalog/<fs>/sources.json`, never against the catalog's own notes:

- **A format with a reference implementation in source** (ext4: the kernel and e2fsprogs at the pinned tags): the code decides. The
  format's documentation is a source too, but where it and the code disagree, the code wins.
- **A format defined by a specification** (VHDX: [MS-VHDX]): the specification decides. Where it says nothing, the catalog may have
  filled the gap from another implementation; that is not an error. Auditors report it as `silent` only when the catalog claims the
  specification says something it does not. What the reference reader really does where the specification is silent is Phase 2's to
  observe.

## Roles and models

| Role | Model | Does |
|---|---|---|
| Orchestrator | Opus (the session that loaded this skill) | Seeds waves, dispatches, runs the scripts, queues fixes, decides when to stop, writes the README lines |
| Auditor | Sonnet | Attacks its slice or records; writes `findings.jsonl` and `examined.tsv` |
| Judge | Opus | Rules on each group of findings from the cited evidence alone |
| Second judge | Opus | Rules blind on a sample of groups another judge ruled on |
| Fixer | Sonnet | A fix unit (conventions section 0) for the records of confirmed findings |

Judges are the one Opus worker in the corpus (an exception to conventions section 0): their ruling is the quality gate, and ruling is
judgement. No judge rules on findings it wrote. The orchestrator does not read source or rule on findings itself.

## Starting points

Auditors that start from the same place find the same things. Every auditor of a wave gets a different starting point, chosen by
`audit-seed.py` from a seed recorded in `wave.json`:

- **Material.** Source auditors get slices of the sources (every file `coverage.py` lists, cut at headings or blank lines), the least
  attacked first, so waves spread over all sources before any slice is attacked twice. Record auditors (about 30%) get records drawn
  at random and try to prove each wrong.
- **Lens.** The angle of attack: a fuzzer author, a forensic examiner, an independent implementer, the checker's maintainer, someone
  porting to big-endian, a historian of versions, an image-builder, a boundary-hunter, and others (the list is in the script).
- **Reading order.** Top down, bottom up, from the middle, definitions first, error paths first, least important first.
- **Name and noise.** A random name and, with `--noise passage`, a passage of unrelated text placed before the task and framed as
  irrelevant. This shifts where the model starts without telling it anything. Whether it adds diversity beyond material, lens and
  order is not known: measure it (below) before relying on it. The noise file must be text we may use freely, for example a
  public-domain book; ask the user before downloading one.
- **Twins.** About 20% of source auditors get exactly another auditor's slices with a different lens, order, name and noise. How
  often twins find the same problem estimates how much the auditors miss.

To test whether noise helps: `--noise mix` (the default) gives a wave's auditors none, name and passage in turn, and a twin always a
different mode from its primary. `audit-check.py --stats` prints findings, drops and confirmed findings per auditor for each mode;
compare them over several waves (a single wave of 10 is too small to decide), and the twins' overlap. Once a mode is clearly best,
use it alone. Record the result in `IMPROVEMENTS.md`.

## A wave

1. **Seed.** `python tools/corpus/common/audit-seed.py --fs <fs> --wave <n> --auditors <k> [--noise passage --noise-file <f>]`.
   Start with 10 to 15 auditors; later waves may be larger once the false-claim rate and the cost per auditor are known.
2. **Attack.** Dispatch one Agent per auditor with the model in `wave.json` and the prompt "Read and follow `<brief>`. Your folder
   is `<folder>`." Run them in parallel. Each ends with a `DONE` file and a summary of two lines; do not read their findings yourself.
3. **Check by script.** `python tools/corpus/common/audit-check.py --fs <fs> --wave <n>`: drops every finding whose quote is not at
   the cited lines, whose `catalog_says` is not in the record, or that is malformed, and groups the rest (several auditors reporting
   the same problem become one group). An auditor whose findings are mostly dropped is noted in the report, and its slices go back
   into the pool.
4. **Judge.** One judge per `judge/batch-<j>.jsonl`, with [judge-brief.md](judge-brief.md) (fill `{fs}`, `{batch}` and
   `{verdicts}` = `judge/verdicts-<j>.jsonl`).
   Then one second judge rules blind on a random 10% of all groups (at least 5); if it disagrees with the first on more than one in
   five, the batches it disagreed in are judged again by a third judge, whose ruling stands.
5. **Count.** `audit-check.py --fs <fs> --wave <n> --stats` prints the wave's numbers and appends them to
   `.corpus-work/<fs>/audit/waves.tsv`.
6. **Fix.** Confirmed `wrong` findings become fix units with the records in `fix-list.txt`; confirmed `missing` findings become new
   records through the step that owns them (corpus-discover elaboration, corpus-invariants, corpus-version-survey). Both go through
   the gates and the one review of conventions section 0. `spec-silent` findings go to the README's For the next phase.
7. **Next wave or stop.**

**Stop** when every slice has been attacked at least once and two waves in a row, each of at least 10 auditors, confirm no major
finding. A major finding is one that changes a test: a wrong offset, size, value, version, placement, writer, option or expected
behaviour, a build that cannot produce the form, or a missing form. Minor findings found on the way are fixed but do not keep the
waves going.

## Sampled audit

1. `python tools/corpus/common/audit-sample.py --fs <fs> --base <rev before the round> --head HEAD --seed <n>` draws the sample.
2. One Opus judge with [sample-brief.md](sample-brief.md) (fill `{fs}`, `{sample}` and `{verdicts}`) rules on every sampled change. It may split the sample into batches for
   Sonnet or Opus subagents (not Haiku) and spot-checks their verdicts.
3. `audit-sample.py --fs <fs> --rates --sample <file> --verdicts <file>` gives the weighted error rate, all and major, with intervals.
4. Every sampled error is fixed as a fix unit. When a kind of change shows a sampled error rate above about 10%, every change of that
   kind in the round is reviewed through the normal review, not just the sampled ones.

## Report

In the README (conventions section 1), under State: the waves run, auditors per wave, confirmed findings per wave (major and minor),
the last two waves' yield, the twins' estimate of what is still missed, and the latest sampled error rate. The "Current as of" line is
written only when the stopping rule is met and the other done checks pass (corpus-discover, "Done means"). Known gaps lists the
slices never attacked, if the run stopped before attacking them all.

The wave folders under `.corpus-work/<fs>/audit/` are working material and are not committed; `waves.tsv` is the record of the run and
its lines go into the README.
