# VHDX: Phase 1 (Discover) report, attempt 1

## Scope

- **Container only** (user decision). VHDX is treated as a container of bytes: a block device. The catalog covers the VHDX file itself: header section, region table, log, BAT and sector bitmap, metadata region, parent locator and differencing chains, and the official operations that change the stored form (create, resize, compact, convert, mirror, merge). The virtual disk's contents are not modelled. No partition table or filesystem is assumed, and test images hold whatever payload a case needs: zeros or sentinel bytes.
- **VHD Set (.vhds) is out of scope** (user decision): it holds no disk data. Pages about VHD Set files were set aside in `sources-skipped.tsv`.
- **Cut-off:** Windows 8 / Windows Server 2012, [MS-VHDX] v1.00 (2012-08-25). Decided by the user: VHDX first shipped there, so no VHDX form predates it.
- **Evidence: published documents only.** [MS-VHDX] (v1.00 and revisions 1.0 to 8.0, with errata) is the authority. Official Microsoft documentation (PowerShell Hyper-V module, Virtual Disk API, WMI, diskpart pages) is used for writers and options. Two definition sources were added:
  - [MS-DTYP] for the GUID byte layout;
  - RFC 3720 section 12.1, for the CRC-32C term only, by user decision.

  Nothing was run on this machine. No Windows program, cmdlet, help text, registry key or system file was used as evidence. Everything only Windows can show is in `observe`.

## Summary

- **Cases:** 218. Of these, 187 are `hypothesis`, 9 `reader-only` and 22 `retired`. The live cases carry 677 `observe` entries.
- **Anchor items:** 1,200 rows. 596 map to cases and 604 are `not-relevant` with a reason. Every anchor list reports 0 unmapped.
- **Source files:** 80 are in `sources-skipped.tsv` with a reason; every other file under `paths` was read by a worker.
- **Invariants:** 95 (layout 19, log 31, metadata 23, bat 10, diff 12, ops 0).
  - Every driver action (169 entries) and every checker action (190 entries) is `unobserved`, each with an `observe` entry. The documents state the rules but not what Windows or Test-VHD does on breaking them.
  - Map coverage: 155 normative statements, 25 error codes and 8 checker outcomes, all mapped or set aside.
- **Version ledger:** 24 rows.
  - `recorded_as`: none 20, field-edit 3, latest 1.
  - `driver_needed`: none 20, latest 4.
  - Checkpoints:
    - v1.00 (Windows 8 / Server 2012) covers 16 rows.
    - Revision 1.0 covers 14 rows. No revision text names its Windows release; by user decision it is assumed to be a release in use and is not dated.
- **Checks:** `lint-catalog.py --done` and `check-citations.py` report 0 problems on cases.jsonl (5,641 citations), invariants.jsonl (2,321) and ledger.jsonl (408).

### Review rounds: confirmed error rate per area

The rate is (corrected + dropped) / verdicts, after settling. Each round was an independent version, a diff against the previous one, a reconcile from the source, a haiku review and a sonnet settle. The user asked for round 3 to see whether the rate drops near zero.

| Area | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Cases: layout | not recorded (first unit failed) | 19% | 1.8% (3/165) |
| Cases: log | 43 corrected; second pass 8.5% | 5.5% | 6.2% (9/145) |
| Cases: metadata | 30% | 4.5% | 5.3% (8/151) |
| Cases: bat | 35% | 15.9% | 2.4% (5/209) |
| Cases: diff | 25% | 9.7% | 2.6% (4/156) |
| Cases: ops | 28% | 20.6% | 6.0% (11/182) |
| Invariants: layout | 9.1% | 1.4% | 1.3% (1/76) |
| Invariants: log | 5.2% | 3.3% | 0% (0/124) |
| Invariants: metadata | 11.9% | 7.6% | 2.2% (2/92) |
| Invariants: bat | 2.3% | 10% | 0% (0/40) |
| Invariants: diff | 3.6% | 0% (48/48 agree) | no round 3 needed |
| Version ledger | 22% | 4.2% | 5.2% (5/96), a re-review, not a redo |

**Result.** Invariants reached 0 to 2.2%. Cases fell sharply for bat, diff, layout and ops, but stayed at 5 to 6% for log, metadata and ops.

The remaining case errors are almost all of one kind: a claim stated as documented that no cited line states. Examples:
- a program "covers differencing disks" when its page says VHD only;
- a field's value or position given as stated when it was derived;
- a writer's release taken from a different API's minimum.

The ledger's round 3 was a fresh review of the round-2 ledger. An independent redo of the ledger had agreed with the first version on 0 of 22 rows, so a third redo would not be comparable.

## Rules and decisions applied

- **Basis.** `specified` is used when [MS-VHDX] or the official page for the program or API states what the record claims. A record whose page states only that an option exists claims no on-disk form; the form is in `observe`. This applies to STATE-001 and 005, TYPE-005 and 006, COMPACT-005 and MIRROR-001 to 004.
- **Reader-only.** A case is `reader-only` only on a quote that writers do not or need not produce the form, or that only another implementation could. Its `written_by` is empty. PLOC-007 went back to `hypothesis` on this rule; REGION-003 and 004 stay reader-only on lines 151 and 245.
- **Probe values** (sizes, counts used to exercise a limit) are labelled derived and kept out of `requires` and `variants`.
- **`field-edit`** (not a skill word) marks a past form no documented writer produces. It is made by editing a latest-written image. It applies to V-003, V-007 and V-014.
- **CRC-32C (V-020).** The checksum is CRC-32C (Castagnoli) in every revision. The constant is printed as 0x11EDC6F41 in revisions 1.0 to 4.0 and as 0x1EDC6F41 from 5.0. By user decision these are two notations of the same CRC, so no stored bytes change.
- **Retired as a group:**
  - STATE-003 and 004, duplicates of PARAM-011 and 009;
  - BLOCK-022 (nonzero reserved FileOffsetMB): wrong, the text says only "reserved";
  - SBM-005 and 006, moved into SBM-004.
  - Links and `applies_to_cases` to retired records were repointed to the replacement, or removed where there is none.
- **Documents that disagree** are kept with both statements cited and the question in `observe`:
  - the block size lists;
  - the 2,040 GB and 64 TB maximums;
  - Optimize-VHD and the WMI method on fixed disks;
  - differencing resize.

## Known gaps

- **Interleave rule.** The [MS-VHDX] line 366 BAT interleave rule has no invariant, because it is not a MUST sentence.
- **No invariant for a cycle in a differencing chain.**
- **Interaction placeholders.** 15 had no target case and were removed: layout 1, diff 2, bat 2, ops 10.
- **Normative statement row 114** (unknown required metadata item) is set aside.
- **Retired DIFF-011.** It describes a child left pointing at a parent that a merge changed. Round 3 found that form three times as produced by an official merge, so it may deserve a live case.

## Notes for Phase 2

- **Writers.** The Windows 8 / Server 2012 and later stack, through New-VHD, Set-VHD, Resize-VHD, Optimize-VHD, Convert-VHD, Merge-VHD, the Virtual Disk API and the Msvm WMI classes. No build flags apply.
- **Field-edit forms.** The 3 field-edit ledger rows need an image written by the latest release, then edited.
- **Observations.** Every invariant needs an observation of what Windows and Test-VHD do; none is documented.
