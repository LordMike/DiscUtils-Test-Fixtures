# Unit: invariants check from source, area `<AREA>` (corpus-invariants step 4)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` (Strict and lenient table, step 4).

Input: `catalog/ext4/work/invariants/check-packets/<AREA>.jsonl`: one line per invariant with only its `id`, the cited check
sites (`class_evidence` and `checker` refs) and its `break` target structure. You are NOT given the rule text, class or expected
behaviour. Source cache: linux v7.3, e2fsprogs v1.47.4 (WSL copy at `~/csrc`).

For each packet line, read the cited kernel site(s) and e2fsck problem code(s) and their fix, and write to
`catalog/ext4/work/invariants/check/<AREA>.jsonl`:
`{"id", "enforces": "<one sentence: what condition the code checks>", "kernel_action": "refuse-mount | error-return | remount-ro |
warn-continue | fallback | none-on-read | not-at-cited-site", "kernel_path": "read | mount | write | alloc | lazy-init | replay",
"e2fsck_action": "fix-no-data-loss | fix-discards-data | report-only | none", "class_by_table": "strict | lenient",
"refs": [...]}`.
Apply the skill's table literally. Where the kernel acts only on a write, allocate, free or lazy-init path (not on read or mount),
record that path; the class then follows the e2fsck action (this is the reading the orchestrator is applying to all areas).
A cited site that does not check what its packet's structure suggests: `not-at-cited-site`, and name the right site if you find it.

Done: one line per packet. Return a short summary: counts by kernel_action and class_by_table.

Note: a kernel refusal that applies only to read-write mounts (a read-only mount proceeds) is recorded as `kernel_action`
`refuse-rw-only`; for the class it counts as tolerated, because a corpus reader is read-only, and the class follows the e2fsck action.

Readings the orchestrator applies to all areas (flagged for the user's review):
- e2fsck only reports or aborts with no fix (`report-only`) and the kernel does not refuse a read-only mount or read: lenient.
- Kernel `remount-ro`: strict, per the table's literal wording.
- Kernel refuses the mount (all mounts): strict, even if e2fsck's fix loses nothing.
- No e2fsck site found: `e2fsck_action` `none`, and say in your log how far you searched.
