---
name: corpus-plan
description: Phase 2 of the filesystem conformance corpus - pack proven test cases into as few disk images as possible and write the image plan. Use this when asked which images to build for a filesystem, how to combine or reduce test images, how to handle mutually exclusive features or format options, how many images are needed, or when proven catalog cases are not yet assigned to an image.
---

# Plan: pack cases into images

Every image costs storage and test-suite complexity, so the aim is the smallest set of images that still holds every proven case.
The catalog's `requires` and `excludes` fields make this a packing problem.

Input: `catalog/<fs>/cases.jsonl` (cases with `status: proven`) and `ledger.jsonl`.
Output: `catalog/<fs>/plan.json` and `catalog/<fs>/not-covered.md`.
Layout, IDs and the orchestrator and worker roles: [../_shared/conventions.md](../_shared/conventions.md).

## Workers

You are the orchestrator: you get the budget from the user, dispatch, run the checks and report.

| Step | Unit | Worker writes | Model tier |
|---|---|---|---|
| Axes and configurations (steps 1-2) | one worker | `work/plan/configurations.json` | mid |
| Assignment and placement (steps 3-7) | one worker | `work/plan/plan.json`, `work/plan/not-covered.md` | mid |
| Constraint check (step 8) | a script, written by a worker once and kept in `tools/corpus/common/` | its report | mid |

Review the check's output and the not-covered list, not the case-by-case assignment. If the check fails, send its report back to the
assignment worker.

## Ask for the budget first

How many images are acceptable for this filesystem is a person's decision, and it shapes everything below. If it has not been given,
propose a number with the trade-off (what the next image would buy) and ask. Do not let the count simply emerge.

## Three kinds of image

| Kind | Holds | Size |
|---|---|---|
| Kitchen-sink | Every case that can coexist under one format configuration | Hundreds of MB logical |
| Format variant | The same population, run against a different set of format-time options | Same |
| Micro-image | One state, or one case that excludes nearly everything else | Tens of MB |

## Steps

1. **Collect the format-time axes.** From `requires`, `excludes` and `variants`, list every option fixed at format time (block size,
   inode size, feature flags, checksum type, journal placement, ...) and its values. Each value a case lists in `variants` is a value
   some configuration must have: a `setting` variant names the option key, a `prose` variant needs its build route read by hand.
   Use each case's effective lists (its route's own, plus its field-edit base's) and the conflict rule of record-format section 6
   (`*` in `excludes` means the option must be absent). Everything needed here is in `cases.jsonl`; if it is not, the case goes back
   to Phase 1, not into this plan as an assumption.
2. **Choose format configurations by pairwise covering.** Pick a small set of configurations such that every pair of option values
   appears together at least once, skipping pairs the catalog marks as excluded. This covers interactions between options without
   building every combination. Each configuration becomes the kitchen-sink image or a format variant.
3. **Assign cases.** Put each case in every configuration whose options satisfy its `requires` and none of its `excludes`. A case that
   fits no configuration needs one added, or a micro-image.
4. **Apply the placement rule for overlap.** For every case with several entries in `applies_to`, make sure each (case's feature,
   object kind) pair occurs at least once somewhere in the corpus. This means a few extra objects, never new case IDs.
5. **Give each state its own micro-image.** An image is in exactly one state (clean, unclean journal, orphans present, mid-migration),
   so states do not share. Keep them as small as the case allows; small images are also the best fuzzing seeds later.
6. **Add the version axis sparingly.** Only ledger rows whose decision was "older driver needed" earn an image. Where an old-form case
   can be produced with an option on the latest tools, fold it into an existing configuration.
7. **Use metadata-only images for huge geometries.** Cases that need a very large volume (structures beyond 16 TiB or 2^32 blocks)
   are captured with the filesystem's metadata imaging tool (`e2image`, `xfs_metadump`, `btrfs-image`, `ntfsclone --metadata`).
   Record in the plan that file data reads back as zeros, so content checks do not apply to that image.
8. **Check the result by script.** Verify mechanically that no image contains two cases that exclude each other, that every image's
   format options satisfy every case in it, that every value of every case's `variants` appears in at least one image holding that
   case, and that every proven case is either in an image or in `not-covered.md`.

## plan.json

```json
{
  "filesystem": "ext4",
  "images": [
    {
      "name": "ext4-kitchen-4k",
      "kind": "kitchen-sink",
      "driver": "latest",
      "format": {"tool": "mkfs.ext4", "options": ["-b", "4096", "-I", "256", "-O", "..."]},
      "device": {"sector_size": 512, "length": 268435456},
      "files": [{"role": "image", "name": "ext4-kitchen-4k.img"}],
      "state": "clean",
      "data": "full",
      "cases": ["EXT4-EXTENTS-001", "EXT4-EXTENTS-002"],
      "placements": [{"case": "EXT4-XATTR-002", "on": ["file", "directory", "symlink"]}]
    }
  ]
}
```

`device` and `files` come from the cases' `device` and `files` fields (record-format section 2): cases that need a different sector
size or device length, or a different set of files (a parent, an extent, an external journal), go to an image that has them. An image
of several files lists each with its role. A file's payload is opaque blocks: an image never requires a case of another format.

Image names are stable and unique within `dataset/<fs>/`. Once an image has been published, a rebuilt version gets a new name.

## not-covered.md

One entry per case left out, with the reason: could not be triggered by official means, needs hardware or a volume size we cannot
produce, costs an image of its own and is not worth it within the budget. A person reviews this list; write the reasons for them.

## Report

Finish with: the number of images by kind, cases covered out of cases proven, what the last image added (so the budget can be
reconsidered), and the not-covered list.

Then update `catalog/<fs>/README.md` (conventions section 1; rewrite, never append): images planned by kind and cases covered under
State, and the not-covered count under Known gaps (the list itself is `not-covered.md`).
