# Getting an origin driver to run

An image is "origin built" when the format's own driver code wrote it. Each format has **one pinned environment**, named at
pre-flight in `sources.json` `environment` (the standard build host of record-format section 12): the hosts, the driver and tool
versions, the checker run (user, 2026-12-12, SI-004). Every record is built and observed there, so a reader or checker word means
the same in every record; a record that cannot be deviates and says so in `how` after `Host:`.

- **The pinned environment.** For ext4: LKL built from the pinned kernel tag with e2fsprogs built from its pinned tag; a QEMU VM only
  for what needs a whole kernel (device mapper crash states), named as part of the same environment. For VHDX: the row below.
- **Set up once.** Before proving starts, one worker builds the pinned tools and driver hosts, writes the setup as scripts in
  `tools/corpus/<fs>/env/`, and records the versions they report. What needs an administrator (a VM, a group membership) is done
  once by a person (conventions section 0, SI-052). Case workers use those scripts and never trigger a prompt.
- **Versions in every result.** Each proof and build records the driver version, the tools version and the route, as reported by the
  running code (`uname -r`, the LKL build's version string, `mkfs.ext4 -V`), not as intended.

| Need | Route | Notes |
|---|---|---|
| Format tools at the pinned version | Build them from the pinned tag on WSL2 or any Linux | e2fsprogs builds in minutes; do not use the distribution's package unless its version matches |
| Fast iteration when the host kernel matches the pin, or the case predates the host | WSL2 (or any Linux) loop mount as root | The kernel is whatever the host runs. Record `uname -r` |
| The pinned driver without a VM; no root; many runs in parallel | LKL (Linux Kernel Library) built from the pinned tag | Real kernel code as a userspace library. Record the tag it was built from |
| A specific older or newer kernel | QEMU VM booting that kernel | Also runs inside WSL2 |
| Crash states (`dm-log-writes`, `dm-flakey`) | QEMU VM | The host kernel may lack these modules |
| NTFS, ReFS, exFAT | Windows VM, driven by `tools/lab` | See `tools/lab/README.md`; reuse its orchestrator and generators |
| VHDX (and other image formats) | Windows host or VM with the Hyper-V module (`New-VHD`, `Mount-VHD`, `Test-VHD`); qemu-img at its pinned tag as the open reader and common writer | The unit's account is in Hyper-V Administrators, set up once by a person. Attach and `Test-VHD` give the reader and checker verdicts; record the Windows build and the module version. Triggers and proofs as in conventions section 4, "Image formats" |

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
