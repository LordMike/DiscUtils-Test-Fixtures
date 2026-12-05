# Unit: version survey step 5, decide per change point (indexes `<FROM>`..`<TO>`)

Include `_common.md`. Read `.claude/skills/corpus-version-survey/SKILL.md` step 5 (the five questions, the record, the kinds table) and
conventions section 3. Inputs: `catalog/ext4/work/version/change-points.jsonl` (line N = index N), `catalog/ext4/checkpoints.json`,
`catalog/ext4/cases.jsonl` (read only, after merge run 6), the checkpoint logs `work/version/*.log.md`, the source cache (linux v7.3,
e2fsprogs v1.47.4, git history for other tags). Do not write cases.jsonl. No commit.

For each change point in your range, answer the five questions in order from the source and documentation (not by trying it):
1. Does it alter bytes on disk? If not: `recorded_as: "none"`, close, no case.
2. Can the latest driver (v7.3) or format tool (e2fsprogs v1.47.4) still write the past form through an option (mount option,
   mke2fs/tune2fs `-O`/`-E`, `-o`, debugfs is NOT an option for this)? Record the exact option.
3. If not, can the latest driver still read it? Then `driver_needed` is the newest release that writes the past form (a checkpoint
   release where possible), and the latest acts as a second oracle.
4. If the latest cannot read it, the older driver both builds and describes.
5. Does a newer driver change the volume merely by mounting (or first write, or an explicit command)? Then a mixed or migrated case
   exists; write it as a new case (`NEW-DECIDE-<FROM>-NNN`) linked to the past-form and current cases, and record `migration`.
   An interrupted conversion that leaves a distinct on-disk state is also a case (kind "Interrupted migration").

Output in `catalog/ext4/work/ledger/`: `decide-<FROM>-<TO>.jsonl`, one record per change point in the skill's format
(`id` "EXT4-V-NNN" with NNN = index zero-padded to 3, `change`, `at`, `cases`, `recorded_as`, `past_form_writable_by_latest`,
`past_form_readable_by_latest`, `migration`, `driver_needed` (a release string or "latest"), `option` where step 2 applies,
`source` citations); `decide-<FROM>-<TO>.patch.jsonl` for new mixed/migrated cases (area patch format, each op with `why`);
`decide-<FROM>-<TO>.log.md`. Self-check: every index in your range has exactly one record; apply your patch to a scratch copy,
lint 0. Return a short summary: counts by recorded outcome (none / latest-with-option / older-driver / older-driver-both), new cases,
the list of driver releases needed.
