---
name: corpus-build
description: Phase 3 of the filesystem conformance corpus - build disk images on the filesystem's own driver from the image plan and record how each was made. Use this when asked to build, generate, rebuild or produce a test image or fixture for a filesystem, to create an image with a dirty journal, crash state, orphan inodes or interrupted operation, to assemble case triggers into an image recipe, or to write a build record or provenance for an image.
---

# Build: produce images on the origin driver

Every image comes from the filesystem's true driver: Linux for ext4, Btrfs and XFS; Windows for NTFS and ReFS. No image is written by
a parser or a third-party implementation, because that would test one guess against another.

Input: `catalog/<fs>/plan.json` and the proven triggers.
Output: `dataset/<fs>/<image>.<ext>` and `<image>.build.json`.
Read [../_shared/conventions.md](../_shared/conventions.md) and [../_shared/environments.md](../_shared/environments.md).

For NTFS and ReFS, this repository already has generators and an orchestrator in `tools/lab`. Extend those; do not build a second
mechanism beside them.

## Workers

You are the orchestrator (see conventions section 0). **One worker per image** runs sections 1 to 6 for that image: it generates the
recipe, runs it in a clean environment, writes the build record, and returns the image's hash and size. A shared piece of tooling that
does not exist yet, such as the deterministic content generator, is its own unit and is done before the image workers start.

Images are independent, so run them in parallel, but no more at once than the build hosts can take. You check each worker's result by
its build record, then hand the image to `corpus-describe`. You do not run recipes or inspect images yourself.

## 1. Generate the recipe

For each image in the plan, generate `tools/corpus/<fs>/recipes/<image>.sh`. It:

1. creates the image file and formats it with exactly the plan's tool and options
2. mounts it
3. runs each planned case's trigger in order, each tagged with its case ID in the log
4. creates the extra objects the plan's `placements` call for
5. syncs and unmounts cleanly, unless an unclean state is the point of the image

The recipe is generated from the plan. If an image needs something different, change the plan or the trigger, then regenerate.

## 2. Deterministic file content

File content is generated, never copied from the host. Each file's bytes are a function of a seed, the file's identity and the byte
offset, so that:

- the manifest needs only seed, length and hole map, with no reference copy of the data
- any reader can check any byte range of any file, including very large ones
- random reads across extent boundaries and holes can be verified, which a whole-file hash does not exercise
- there is no licensing question about what the image contains

Put the generator in `tools/corpus/common/` and use the same one for every filesystem. The existing NTFS and ReFS datasets use a
different seeded scheme (`tools/lab`, `Seeded.cs`); leave those as they are.

## 3. Run it in a clean environment

Start from a clean VM, LKL instance or freshly created loop device each time. Pin what can be pinned (volume UUID, directory hash seed,
explicit timestamps where the API allows) so that rebuilds differ as little as possible.

Do not expect two runs to be byte-identical; allocation order and change times cannot be fully controlled. The committed image is the
artefact. The recipe is provenance.

## 4. States: interrupting the filesystem

Reach unclean states by official or semi-official means before considering anything else:

| Method | Gives |
|---|---|
| `dm-log-writes` | Records every write and replays to any barrier: a crash-consistent image at a chosen point |
| `dm-flakey` | A device that starts dropping or failing writes on schedule |
| VM hard kill, or copying the block device while mounted | The simplest unclean image |
| The filesystem's own shutdown or abort control | Stops it with the log unflushed |
| The format tools' journal-writing commands (`debugfs` for ext) | Transactions written but not replayed |
| Windows VM hard power-off, or the cut-off copy in `tools/lab` | NTFS or ReFS with a dirty log |

For an unclean image, also keep the state just before the interruption if the method allows it; `corpus-describe` needs it.

Editing an image's bytes directly is the last resort and a person's call. If it is done, record every changed byte range and why in
the build record.

## 5. Pitfalls

- **Delayed allocation.** Structures may not exist on disk until a sync. Sync explicitly.
- **Thresholds.** A structure that appears only past a limit must be pushed past it on purpose. The trigger was proven on a scratch
  image; a different format configuration can move the threshold. `corpus-describe` will catch it, so expect to come back.
- **Mounting changes images.** After the build, nothing mounts the image read-write again. All later work is on copies.
- **Older drivers.** For images the plan assigns to an older driver, make sure a newer driver never mounts the original, even
  read-only, until it has been hashed and copied.

## 6. Write the build record

`dataset/<fs>/<image>.build.json`:

- image name, plan entry, and the recipe with case IDs per step
- driver: kernel version or OS build, and how it was hosted
- format tool and version, and the exact format command line
- anything pinned (UUID, seeds), and the content generator's seed
- state: clean, or which interruption method at which point
- the image's files, each with its role (`image`, `descriptor`, `extent`, `parent`, `log`, `journal`), SHA-256 and length
- the device geometry used (sector size, length)
- any post-build manipulation, byte range by byte range

Record these from the tools' own output (`uname -r`, `mkfs.ext4 -V`, `sha256sum`), not from what you intended to run.

## 7. Store it

Images go through Git LFS; `.gitattributes` already covers the common image and archive extensions. Check with `git lfs ls-files`
before committing. Before publishing any image, confirm it holds only generated content: an image built in a clean environment from
this recipe does, but one built on a reused disk may carry old data in free space.

## Report

Finish with: images built, their sizes and hashes, anything that had to deviate from the plan, and then run `corpus-describe`. A build
is not finished until the evidence report says its cases are present. Update images built under State in `catalog/<fs>/README.md`
(conventions section 1).
