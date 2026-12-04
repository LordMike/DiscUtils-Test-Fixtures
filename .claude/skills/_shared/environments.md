# Getting an origin driver to run

An image is "origin built" when the filesystem's own driver code wrote it. How that code is hosted does not matter, as long as the
build record says exactly which version it was. Pick the lightest route that reaches the case.

| Need | Route | Notes |
|---|---|---|
| Latest Linux driver, fast iteration | WSL2 (or any Linux) loop mount as root | The kernel is whatever the host runs. Record `uname -r` |
| No root, many builds in parallel | LKL (Linux Kernel Library) | Real kernel code as a userspace library. Tracks one kernel release; record which |
| A specific older or newer kernel | QEMU VM booting that kernel | Also runs inside WSL2 |
| Crash states (`dm-log-writes`, `dm-flakey`) | QEMU VM | The host kernel may lack these modules |
| NTFS, ReFS, exFAT | Windows VM, driven by `tools/lab` | See `tools/lab/README.md`; reuse its orchestrator and generators |

The notes on LKL and on which modules WSL2 ships are from memory. Check before relying on them, and record what you find here.

## Linux, loop mount

```sh
truncate -s 256M scratch.img
mkfs.ext4 -q <options> scratch.img          # record the full command line and `mkfs.ext4 -V`
sudo mount -o loop scratch.img /mnt/scratch
MNT=/mnt/scratch sh tools/corpus/ext4/triggers/<CASE-ID>.sh
sudo umount /mnt/scratch
```

Format tools (`mkfs.*`, `debugfs`, `dumpe2fs`, `xfs_db`, `btrfs inspect-internal`) are userspace programs and run directly; they do not
need the VM or LKL. Record their versions separately from the kernel's.

## What to record, always

- kernel version or OS build, and how it was hosted (host, LKL, VM)
- format tool name and version
- the exact format command line
- anything pinned to make the result more repeatable (UUID, hash seed, explicit timestamps)

## Reading an image back without changing it

Mounting can replay a journal, update access times, or migrate structures to a newer form. Before any read-back:

1. Copy the image and work on the copy.
2. Hash the original before and after; fail if it changed.
3. Mount read-only, and disable journal replay when the as-is view is wanted (`-o ro,noload` for ext4).
