# Unit: audit every `since: "<= v2.6.28"` against the cut-off tags

Include `_common.md`. Read conventions section 3. Readers found cases clamped to `"<= v2.6.28"` whose feature does not exist at that
tag (FASTCOMMIT-003/-004, STATE-005). Audit them all.

1. By script, list every non-retired case in `catalog/ext4/cases.jsonl` (read only) with `since` `"<= v2.6.28"`, and also apply
   the pending patches `catalog/ext4/work/version/*.patch.jsonl` and `catalog/ext4/work/fix/INTERACT-*.patch.jsonl` to a scratch
   copy so you audit the values those set too.
2. For each, check that the on-disk form exists at linux `v2.6.28` (`git show v2.6.28:<path>` in the linux cache) or, for a
   tool-written form, at e2fsprogs `v1.41.3`: the struct field, flag or constant it needs is defined AND something at that tag
   writes it. A script that greps the needed symbols at the tag is a good first pass; read the code where the grep is not
   conclusive.
3. Where the form is not there, find the first release that writes it (`git log -S` + `git describe --contains`) and write a `set
   since` op (and `written_by.from` if it is also clamped) with the citation.
4. Settle one conflict: `NEW-Vv2.6.28-003` (in `work/version/v2.6.28.patch.jsonl`) says the kernel wrote bit 0x800 as
   `EXT4_ECOMPR_FL` through v3.19; the v3.16 and v1.41.3 readers say no kernel or e2fsprogs code ever set it. Read both and decide:
   if nothing ever wrote it, the new case must be dropped (write a `drop` note in your log naming it; do not edit the other
   patch) and the anchor item recorded as never written.

Output `catalog/ext4/work/fix/CLAMP.patch.jsonl` (area patch format, `why` on each op) and `CLAMP.log.md` (each audited case: kept
with evidence, or changed). Do not write cases.jsonl, do not commit. Return counts: audited, kept, changed, and the 0x800 decision.
