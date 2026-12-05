# Check compare summary

| area | invariants | checked | disagree | not at cited site |
|---|---|---|---|---|
| CRYPT | 20 | 20 | 0 | 0 |
| DIR | 39 | 39 | 0 | 0 |
| EXTENTS | 29 | 29 | 0 | 0 |
| FASTCOMMIT | 8 | 8 | 0 | 0 |
| GROUPS | 36 | 36 | 0 | 1 |
| HTREE | 24 | 24 | 0 | 0 |
| INLINE | 12 | 12 | 1 | 2 |
| INODE | 43 | 43 | 0 | 0 |
| JOURNAL | 43 | 43 | 0 | 0 |
| ORPHAN | 20 | 20 | 0 | 1 |
| QUOTA | 15 | 15 | 0 | 0 |
| SUPER | 54 | 54 | 0 | 0 |
| VERITY | 18 | 18 | 0 | 0 |
| XATTR | 35 | 35 | 0 | 0 |
| total | 396 | 396 | 1 | 4 |

## Disagreements (class in invariants.jsonl, class_by_table from the check)

- EXT4-INV-INLINE-007: class lenient, by table strict (kernel not-at-cited-site/read, e2fsck fix-no-data-loss)

## Not at cited site

- EXT4-INV-GROUPS-030
- EXT4-INV-INLINE-002
- EXT4-INV-INLINE-007
- EXT4-INV-ORPHAN-006

## Not settled (merge.log.md section 7), listed separately

- EXT4-INV-CRYPT-001: class strict, by table strict, agree (kernel error-return/read, e2fsck fix-no-data-loss)
- EXT4-INV-CRYPT-003: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-004: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-005: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-006: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-007: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-008: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-009: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-010: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-011: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-012: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-CRYPT-013: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-EXTENTS-022: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-EXTENTS-025: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-EXTENTS-028: class strict, by table strict, agree (kernel warn-continue/write, e2fsck none)
- EXT4-INV-FASTCOMMIT-005: class lenient, by table lenient, agree (kernel fallback/replay, e2fsck report-only)
- EXT4-INV-GROUPS-013: class lenient, by table lenient, agree (kernel error-return/lazy-init, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-014: class lenient, by table lenient, agree (kernel error-return/lazy-init, e2fsck none)
- EXT4-INV-GROUPS-020: class lenient, by table lenient, agree (kernel error-return/write, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-022: class lenient, by table lenient, agree (kernel error-return/write, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-024: class lenient, by table lenient, agree (kernel error-return/alloc, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-025: class lenient, by table lenient, agree (kernel error-return/alloc, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-033: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-034: class strict, by table strict, agree (kernel none-on-read/read, e2fsck fix-discards-data)
- EXT4-INV-GROUPS-035: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-036: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-GROUPS-037: class lenient, by table lenient, agree (kernel error-return/alloc, e2fsck fix-no-data-loss)
- EXT4-INV-HTREE-004: class strict, by table strict, agree (kernel error-return/read, e2fsck fix-no-data-loss)
- EXT4-INV-HTREE-018: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-HTREE-024: class lenient, by table lenient, agree (kernel warn-continue/read, e2fsck fix-discards-data)
- EXT4-INV-INLINE-009: class lenient, by table lenient, agree (kernel warn-continue/read, e2fsck fix-no-data-loss)
- EXT4-INV-INLINE-011: class lenient, by table lenient, agree (kernel error-return/write, e2fsck none)
- EXT4-INV-JOURNAL-017: class strict, by table strict, agree (kernel refuse-mount/mount, e2fsck fix-no-data-loss)
- EXT4-INV-JOURNAL-024: class strict, by table strict, agree (kernel refuse-mount/replay, e2fsck fix-discards-data)
- EXT4-INV-JOURNAL-030: class strict, by table strict, agree (kernel none-on-read/mount, e2fsck fix-discards-data)
- EXT4-INV-ORPHAN-008: class lenient, by table lenient, agree (kernel none-on-read/mount, e2fsck fix-no-data-loss)
- EXT4-INV-ORPHAN-013: class lenient, by table lenient, agree (kernel none-on-read/mount, e2fsck fix-no-data-loss)
- EXT4-INV-ORPHAN-015: class lenient, by table lenient, agree (kernel none-on-read/mount, e2fsck fix-no-data-loss)
- EXT4-INV-ORPHAN-018: class lenient, by table lenient, agree (kernel error-return/write, e2fsck report-only)
- EXT4-INV-ORPHAN-019: class lenient, by table lenient, agree (kernel warn-continue/write, e2fsck report-only)
- EXT4-INV-QUOTA-004: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck fix-no-data-loss)
- EXT4-INV-QUOTA-005: class strict, by table strict, agree (kernel none-on-read/mount, e2fsck fix-discards-data)
- EXT4-INV-SUPER-010: class strict, by table strict, agree (kernel refuse-mount/mount, e2fsck report-only)
- EXT4-INV-SUPER-013: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck report-only)
- EXT4-INV-SUPER-025: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck report-only)
- EXT4-INV-SUPER-026: class lenient, by table lenient, agree (kernel none-on-read/mount, e2fsck report-only)
- EXT4-INV-SUPER-027: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck none)
- EXT4-INV-SUPER-028: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck report-only)
- EXT4-INV-SUPER-040: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck fix-no-data-loss)
- EXT4-INV-SUPER-041: class lenient, by table lenient, agree (kernel refuse-rw-only/mount, e2fsck fix-no-data-loss)
- EXT4-INV-VERITY-018: class strict, by table strict, agree (kernel error-return/read, e2fsck none)
- EXT4-INV-XATTR-006: class strict, by table strict, agree (kernel none-on-read/read, e2fsck fix-discards-data)
- EXT4-INV-XATTR-013: class strict, by table strict, agree (kernel none-on-read/read, e2fsck fix-discards-data)
- EXT4-INV-INODE-019: class strict, by table strict, agree (kernel none-on-read/read, e2fsck fix-discards-data)
- EXT4-INV-INLINE-006: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)
- EXT4-INV-INODE-041: class strict, by table strict, agree (kernel error-return/read, e2fsck fix-no-data-loss)
- EXT4-INV-HTREE-002: folded into EXT4-INV-INODE-041 (settle); not compared
- EXT4-INV-INLINE-013: class lenient, by table lenient, agree (kernel none-on-read/read, e2fsck fix-no-data-loss)

58 invariants listed

## Check lines of invariants folded by the settle step (not compared)

- EXT4-INV-HTREE-002: folded into EXT4-INV-INODE-041

## Invariants without a check line: 0

