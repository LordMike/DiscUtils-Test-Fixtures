# Unit: source check for the 10 unchecked cases (second reader), then compare

Two stages; stage 1 must be blind to case wording.

Stage 1 (blind). Include `_common.md`. Generate packets for exactly these ids with
`tools/corpus/ext4/make_check_packets.py --ids ... --out catalog/ext4/work/check-r3/packets.jsonl`:
EXT4-CASEFOLD-032, EXT4-CRYPT-042, EXT4-EAINODE-021, EXT4-INLINE-039, EXT4-INODE-040, EXT4-JOURNAL-059, EXT4-NAMES-019,
EXT4-STATE-029, EXT4-STATE-030, EXT4-XATTR-035.
Spawn ONE sonnet subagent with the text of `briefs/check-read.md`, AREA = r3, input `work/check-r3/packets.jsonl`, output
`work/check-r3/r3.jsonl`. It must not see case wording. Wait for it.

Stage 2 (compare; you may now read cases.jsonl). For each case compare the reader's statements with the case's subject, form,
since, written_by, notes. Classify: agree / minor (wording) / disagree. For each minor or disagree, write a fix op to
`work/fix/R3CHECK.patch.jsonl` (patch format, each op with `why`; ops `set`/`append`, or `retire` with reason if the form does not
exist). Do NOT apply it. Write `work/check-r3/compare.log.md`.

Return: per case verdict, ops written.
