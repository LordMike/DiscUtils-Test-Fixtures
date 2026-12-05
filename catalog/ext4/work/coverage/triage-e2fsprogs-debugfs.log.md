# Coverage triage: e2fsprogs debugfs (direct files, bucket triage)

Input: 7 presort rows (repo e2fsprogs, path directly in debugfs/, bucket triage). No extra rows.

Read in the pinned source (e2fsprogs v1.47.4, debugfs/): Android.bp, Makefile.in, debug_cmds.ct (head and grep of request table), debugfs.h (declarations), extent_cmds.ct (head), journal.h (full), ro_debug_cmds.ct (full).

Checked: every request in ro_debug_cmds.ct (30) maps to a request in debug_cmds.ct, so the read-only table is a subset and was skipped.

Not checked in full: debug_cmds.ct and extent_cmds.ct were read only in their first part; the read decision rests on the write-capable entries visible there, so the full files are not needed for this decision.

Unresolved: none.
