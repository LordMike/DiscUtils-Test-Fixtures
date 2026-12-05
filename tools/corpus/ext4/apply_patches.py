#!/usr/bin/env python3
"""Apply the wave-2 area patches (and later since patches) to the ext4 catalog.

Usage:
    python tools/corpus/ext4/apply_patches.py                 dry run: plan, report, record the cases.jsonl hash
    python tools/corpus/ext4/apply_patches.py --apply         write cases.jsonl, ledger-candidates.jsonl, leads, log
    python tools/corpus/ext4/apply_patches.py --apply --rebase   apply patch files that are new or changed since the
                                                              last apply, on top of the current cases.jsonl (for
                                                              example work/fix/SINCE3.patch.jsonl) and skip the
                                                              "cases.jsonl changed since the dry run" refusal
    --no-checks   do not run lint-catalog.py, check_map.py and coverage.py after --apply

Inputs  (catalog/ext4/work/fix/, work/version/, work/settle/, work/ledger/ as `ledger/<name>`): <AREA>.patch.jsonl, <AREA>.ledger.jsonl, <AREA>.invariant-leads.jsonl,
        merge-decisions.json (hand decisions: conflicts, supersedes pairs, ID overrides, ledger choices)
State   merge-state.json: hashes of the patch files already applied, the NEW-* -> real ID map, applied ledger ops.
Output  catalog/ext4/cases.jsonl, catalog/ext4/ledger-candidates.jsonl, catalog/ext4/not-covered.md (retired
        not-covered cases), catalog/ext4/work/invariants/leads.jsonl, work/fix/merge.log.md

Rules (briefs/wave2-patch-merge.md):
 1. every op is checked: target exists (or is a NEW-* of some patch), field is in the case record, no two patches set
    the same field of one case to different values unless merge-decisions.json decides it
 2. `new` records get the next real ID of their feature (never reusing one), NEW-* references are rewritten everywhere,
    reverse links are added for interacts_with, and supersedes / superseded_by are normalised to the English direction
    (the newer case `supersedes` the past form, the past form is `superseded_by` the newer one)
 3. set / append / retire; a retired case keeps its record (status retired, reason in notes); references to it in
    requires / excludes / interacts_with / supersedes / superseded_by of other cases are removed and logged
 4. since is spelled `vX.Y` (no -rc), `e2fsprogs vX.Y[.Z]`, or `<= v2.6.28` for anything at or before the cut-off
 5. ledger replacements and additions are applied, rows several areas emitted are merged when one row's versions
    are contained in the other's, and kept apart when they name different versions
 6. invariant leads of all areas are collected in work/invariants/leads.jsonl
Idempotent: a second run with nothing new changes nothing.
"""
import argparse
import collections
import difflib
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CAT = os.path.join(ROOT, 'catalog', 'ext4')
FIX = os.path.join(CAT, 'work', 'fix')
VERSION = os.path.join(CAT, 'work', 'version')
SETTLE = os.path.join(CAT, 'work', 'settle')
LEDGERDIR = os.path.join(CAT, 'work', 'ledger')
CASES = os.path.join(CAT, 'cases.jsonl')
LEDGER = os.path.join(CAT, 'ledger-candidates.jsonl')
LEADS = os.path.join(CAT, 'work', 'invariants', 'leads.jsonl')
LEADS_INTERACT = os.path.join(CAT, 'work', 'invariants', 'leads-interact.jsonl')
NOTCOVERED = os.path.join(CAT, 'not-covered.md')
STATE = os.path.join(FIX, 'merge-state.json')
DECISIONS = os.path.join(FIX, 'merge-decisions.json')
LOG = os.path.join(FIX, 'merge.log.md')

FIELDS = ['id', 'feature', 'name', 'status', 'basis', 'source', 'since', 'version_signal', 'written_by', 'supersedes',
          'superseded_by', 'applies_to', 'interacts_with', 'requires', 'excludes', 'variants', 'producible_by',
          'trigger', 'proof', 'logical_effect', 'notes']
LIST_FIELDS = {'source', 'applies_to', 'interacts_with', 'requires', 'excludes', 'variants'}
# `NEW-<feature>-<nnn>` where the feature may carry hyphens and dots (`NEW-INTERACT-DIRENT-001`) and version-survey ids are
# `NEW-Vv2.6.28-001`, `NEW-V1450-001`; `NEW-R<nn>-<nnn>` are wave-2 note references in prose, not record ids.
NEWREF = re.compile(r'NEW-(?!R\d\d-)[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*?-\d{3}(?!\d)')
CASEID = re.compile(r'EXT4-[A-Z0-9]+-\d{3}')
CUTOFF = {'linux': (2, 6, 28), 'e2fsprogs': (1, 41, 3)}
CLAMP = '<= v2.6.28'


# ---------------------------------------------------------------- io helpers

def sha(path):
    if not os.path.exists(path):
        return None
    with open(path, 'rb') as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def sha_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding='utf-8') as handle:
            for number, line in enumerate(handle, 1):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError as error:
                        sys.exit(f'{path}:{number}: not JSON ({error})')
    return rows


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')


def read_json(path, default):
    if os.path.exists(path):
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    return default


def write_json(path, value):
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(value, handle, indent=1, ensure_ascii=False, sort_keys=True)
        handle.write('\n')


def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------- release spelling

VER = re.compile(r'^\s*(?:(e2fsprogs|linux|kernel)\s+)?v?(\d+)\.(\d+)(?:\.(\d+))?(-rc\d+)?', re.IGNORECASE)


def parse_since(text):
    """-> (repo, (a, b, c)) or None. repo is 'linux' or 'e2fsprogs'."""
    if not isinstance(text, str) or text.startswith('<='):
        return None
    match = VER.match(text)
    if not match:
        return None
    word, a, b, c = match.group(1), int(match.group(2)), int(match.group(3)), match.group(4)
    third = int(c) if c is not None else 0
    if word and word.lower() == 'e2fsprogs':
        repo = 'e2fsprogs'
    elif word:
        repo = 'linux'
    elif a == 1 and b >= 0:
        repo = 'e2fsprogs'
    elif a == 2 and c is not None or 3 <= a <= 12:
        repo = 'linux'
    else:
        return None
    return repo, (a, b, third), match


def normalise_since(text):
    """Return (new_value, moved_text). moved_text is free text that carried more than the release (to cite)."""
    if text is None:
        return None, None
    parsed = parse_since(text)
    if not parsed:
        return text, None
    repo, key, match = parsed
    a, b, c = key
    c_given = match.group(4) is not None
    rest = text[match.end():].strip()
    if repo == 'linux':
        release = f'v{a}.{b}.{c}' if (a == 2 and c_given) else f'v{a}.{b}'
    else:
        release = f'e2fsprogs v{a}.{b}' + (f'.{c}' if c_given else '')
    if key <= CUTOFF[repo]:
        value = CLAMP
    else:
        value = release
    moved = None
    if rest and rest not in ('(tools)', '(e2fsck check)') and len(text) > 40:
        moved = text
    return value, moved


def parse_all(text):
    found = []
    for m in re.finditer(r'(?:(e2fsprogs|linux|kernel)\s+)?(?<![\w.])v?(\d+\.\d+(?:\.\d+)?)(?:-rc\d+)?(?![\w.]*\d)', text, re.IGNORECASE):
        found.append(m.group(0))
    return found


def since_key(text):
    parsed = parse_since(text)
    return (parsed[0], parsed[1]) if parsed else None


# ---------------------------------------------------------------- loading

def patch_files():
    names = sorted(glob.glob(os.path.join(FIX, '*.patch.jsonl')) + glob.glob(os.path.join(VERSION, '*.patch.jsonl')) +
                   glob.glob(os.path.join(SETTLE, '*.patch.jsonl')) + glob.glob(os.path.join(LEDGERDIR, '*.patch.jsonl')))

    def rank(path):
        base = area_of(path)
        # area patches first, then SINCE*, then the settle patches (work/settle, `NEW-SETTLE-*`), then the version-survey
        # patches, CLAMP last (its `since` values win). All `set` ops run before all `append` ops, so an append of a case
        # whose `source` list a settle patch sets as a whole still lands.
        directory = os.path.dirname(path)
        # the ledger decide patches (work/ledger, `NEW-DECIDE-*`) rank with the version-survey patches
        group = (4 if base == 'CLAMP' else 3 if directory in (VERSION, LEDGERDIR) else 2 if directory == SETTLE
                 else 1 if base.startswith('SINCE') else 0)
        return (group, base)
    return sorted(names, key=rank)


def state_key(path):
    """Key of a patch file in merge-state.json: the file name, `settle/<name>` for work/settle (CRYPT.patch.jsonl exists in
    work/fix and work/settle, so the bare name would collide), `ledger/<name>` for work/ledger."""
    if os.path.dirname(path) == SETTLE:
        return 'settle/' + os.path.basename(path)
    if os.path.dirname(path) == LEDGERDIR:
        return 'ledger/' + os.path.basename(path)
    return os.path.basename(path)


def area_of(path):
    name = os.path.basename(path)
    for suffix in ('.patch.jsonl', '.ledger.jsonl', '.invariant-leads.jsonl'):
        if name.endswith(suffix):
            return name[:-len(suffix)]
    return name.split('.')[0]


class Log:
    def __init__(self):
        self.sections = collections.OrderedDict()

    def add(self, section, line):
        self.sections.setdefault(section, []).append(line)

    def render(self, headings=None):
        out = []
        for section, lines in self.sections.items():
            out.append(f'## {section}')
            out.append('')
            out.extend(lines if lines else ['(none)'])
            out.append('')
        return '\n'.join(out)


# ---------------------------------------------------------------- the merge

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--rebase', action='store_true')
    ap.add_argument('--no-checks', action='store_true')
    args = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    log = Log()
    state = read_json(STATE, {'patches': {}, 'ledger_ops': [], 'new_ids': {}, 'runs': 0})
    decisions = read_json(DECISIONS, {})
    cur_sha = sha(CASES)

    cases = {r['id']: r for r in read_jsonl(CASES)}
    original = {i: json.dumps(r, sort_keys=True) for i, r in cases.items()}
    ledger = read_jsonl(LEDGER)

    # ---- pending patch files
    files = patch_files()
    pending = [f for f in files if state['patches'].get(state_key(f)) != sha(f)]
    ledger_files = sorted(glob.glob(os.path.join(FIX, '*.ledger.jsonl')),
                          key=lambda p: (area_of(p).startswith('SINCE'), area_of(p)))
    ledger_ops = []
    for path in ledger_files:
        for number, op in enumerate(read_jsonl(path)):
            key = sha_text(os.path.basename(path) + ':' + canon(op))
            if key not in state['ledger_ops']:
                ledger_ops.append((area_of(path), number, op, key))

    leads_rows = []
    for path in sorted(glob.glob(os.path.join(FIX, '*.invariant-leads.jsonl'))):
        for row in read_jsonl(path):
            leads_rows.append(dict(row, **{'from': area_of(path)}) if 'from' not in row else row)

    if not pending and not ledger_ops:
        if args.apply:
            write_leads(leads_rows)
        print('nothing pending: every patch and ledger file is already applied.')
        return 0

    if args.apply and not args.rebase:
        recorded = state.get('dryrun')
        if recorded != cur_sha:
            print('refusing: cases.jsonl is not the file the last dry run saw '
                  f'(dry run {recorded and recorded[:12]}, now {cur_sha[:12]}). Run without --apply first, or use --rebase.')
            return 2

    ops = []
    for path in pending:
        for number, op in enumerate(read_jsonl(path), 1):
            ops.append((area_of(path), number, op))

    # decisions.drop_form: a past form whose every writer ends before the cut-off is out of scope. Its `new` op and the ops
    # that set a link to it are skipped; any other mention of its NEW-* id (notes, other records) is replaced by `text`, and
    # a link field of a remaining record that pointed to it goes to `link_replace` (or is cleared). `extra_ops` are ops the
    # decision adds (for example the link that now skips the dropped form).
    drop_form = decisions.get('drop_form', {})
    if drop_form:
        def scrub(value, field=None):
            if isinstance(value, str):
                for dropped, spec in drop_form.items():
                    if value == dropped and field in ('supersedes', 'superseded_by'):
                        return spec.get('link_replace')
                    value = value.replace(dropped, spec['text'])
                return value
            if isinstance(value, list):
                out = []
                for v in value:
                    if field == 'interacts_with' and v in drop_form:
                        continue
                    out.append(scrub(v, field))
                return out
            if isinstance(value, dict):
                return {k: scrub(v, k) for k, v in value.items()}
            return value
        kept = []
        for area, number, op in ops:
            hit = [n for n in drop_form if (op.get('op') == 'new' and op['record']['id'] == n) or
                   (op.get('op') != 'new' and (op.get('id') == n or op.get('value') == n))]
            if hit:
                log.add('Out-of-scope past forms dropped (decisions.drop_form)',
                        f'- {area}:{number}: skipped {op["op"]} {hit[0]} {op.get("field", "")}')
            else:
                new_op = scrub(op) if NEWREF.search(json.dumps(op)) and any(n in json.dumps(op) for n in drop_form) else op
                if new_op != op:
                    log.add('Out-of-scope past forms dropped (decisions.drop_form)',
                            f'- {area}:{number}: {op["op"]} {op.get("id") or op["record"]["id"]} {op.get("field", "")}: mention of a dropped form replaced by text')
                kept.append((area, number, new_op))
        for number, op in enumerate(decisions.get('extra_ops', []), 1):
            kept.append(('decisions', number, op))
            log.add('Out-of-scope past forms dropped (decisions.drop_form)', f'- extra op from decisions: {json.dumps(op, ensure_ascii=False)[:200]}')
        ops = kept

    # decisions.drop_new: NEW-* records that are not merged; their `new` op and every op that mentions them are skipped
    dropped_new = decisions.get('drop_new', {})
    if dropped_new:
        kept = []
        for area, number, op in ops:
            hit = [n for n in dropped_new if n in json.dumps(op)]
            if hit:
                log.add('Skipped ops (decisions.drop_new)', f'- {area}:{number}: {op["op"]} {op.get("id") or op["record"]["id"]}'
                        f' {op.get("field", "")} (mentions {hit[0]}): {dropped_new[hit[0]][:140]}')
            else:
                kept.append((area, number, op))
        ops = kept

    # decisions.skip_ops: ops of a patch that are not applied, matched by op, id (and field when given). Each entry:
    # {"area": patch name, "op": ..., "id": ..., "field": optional, "value_contains": optional text that the op's value must
    # contain (picks one of several appends to one field), "reason": ...}. Patch files stay untouched.
    skip_ops = decisions.get('skip_ops', [])
    if skip_ops:
        kept = []
        for area, number, op in ops:
            hit = [s for s in skip_ops if s['area'] == area and s['op'] == op.get('op') and s['id'] == op.get('id') and
                   ('field' not in s or s['field'] == op.get('field')) and
                   ('value_contains' not in s or s['value_contains'] in json.dumps(op.get('value'), ensure_ascii=False))]
            if hit:
                log.add('Skipped ops (decisions.skip_ops)', f'- {area}:{number}: {op["op"]} {op["id"]} {op.get("field", "")}: {hit[0]["reason"][:140]}')
            else:
                kept.append((area, number, op))
        ops = kept

    errors = []
    notes = collections.defaultdict(list)

    # ---- NEW ids
    new_map = dict(state['new_ids'])
    new_records = {}
    for area, number, op in ops:
        if op['op'] == 'new':
            nid = op['record']['id']
            if not NEWREF.fullmatch(nid):
                errors.append(f'{area}:{number}: new record id {nid} is not NEW-*')
            if nid in new_records:
                errors.append(f'{nid} defined twice')
            new_records[nid] = (area, op)
    counters = collections.defaultdict(int)
    for cid in list(cases) + list(new_map.values()):
        m = re.fullmatch(r'(EXT4-[A-Z0-9]+)-(\d{3})', cid)
        if m:
            counters[m.group(1)] = max(counters[m.group(1)], int(m.group(2)))
    overrides = decisions.get('id_overrides', {})
    for nid in sorted(new_records):
        if nid in new_map:
            continue
        feature = new_records[nid][1]['record'].get('feature')
        if nid in overrides:
            real = overrides[nid]
            if real in cases or real in new_map.values():
                errors.append(f'{nid}: override {real} is taken')
        else:
            counters[feature] += 1
            real = f'{feature}-{counters[feature]:03d}'
        new_map[nid] = real
    # overrides that took a free low number must not be handed out twice
    for nid, real in list(new_map.items()):
        if list(new_map.values()).count(real) > 1:
            errors.append(f'{real} assigned twice')

    def res(i):
        return new_map.get(i, i) if isinstance(i, str) else i

    def rewrite(value):
        if isinstance(value, str):
            return NEWREF.sub(lambda m: new_map.get(m.group(0), m.group(0)), value)
        if isinstance(value, list):
            return [rewrite(v) for v in value]
        if isinstance(value, dict):
            return {k: rewrite(v) for k, v in value.items()}
        return value

    for nid, (area, op) in sorted(new_records.items()):
        for token in NEWREF.findall(json.dumps(op['record'])):
            if token not in new_map and token not in state['new_ids']:
                errors.append(f'{nid}: reference {token} has no definition')

    # ---- validate ops
    valid_ids = set(cases) | set(new_map.values())
    for area, number, op in ops:
        kind = op.get('op')
        if kind == 'new':
            record = op['record']
            for field in record:
                if field not in FIELDS:
                    errors.append(f'{area}:{number}: new {record["id"]}: unknown field {field}')
            continue
        if kind not in ('set', 'append', 'retire'):
            errors.append(f'{area}:{number}: unknown op {kind}')
            continue
        target = res(op.get('id'))
        if target not in valid_ids:
            errors.append(f'{area}:{number}: {kind} target {op.get("id")} does not exist')
        if kind in ('set', 'append'):
            field = op.get('field')
            if field not in FIELDS or field == 'id':
                errors.append(f'{area}:{number}: {kind} on {op.get("id")}: field {field} is not in the case record')
            elif kind == 'append' and field not in LIST_FIELDS and field not in ('notes', 'logical_effect', 'trigger', 'proof'):
                errors.append(f'{area}:{number}: append on non-list field {field} of {op.get("id")}')
            elif kind == 'set' and field in LIST_FIELDS and not isinstance(op.get('value'), list):
                errors.append(f'{area}:{number}: set of list field {field} on {op.get("id")} needs a list')
        for token in NEWREF.findall(json.dumps(op)):
            if token not in new_map:
                errors.append(f'{area}:{number}: reference {token} has no definition')

    # ---- conflicts: the same field of one case set to different values by different patch files
    setters = collections.defaultdict(list)
    for area, number, op in ops:
        if op.get('op') == 'set' and op.get('field') in FIELDS:
            value = rewrite(op['value'])
            if op['field'] == 'since':
                value = normalise_since(value)[0]
            setters[(res(op['id']), op['field'])].append((area, number, canon(value), value))
    conflicts = {}
    for (cid, field), items in setters.items():
        if len({i[2] for i in items}) > 1 and len({i[0] for i in items}) > 1:
            conflicts[f'{cid}|{field}'] = items
        elif len({i[2] for i in items}) > 1:
            notes['same-patch repeated set (last wins)'].append(f'{cid}.{field} in {items[0][0]}')
    decided = decisions.get('conflicts', {})
    unresolved = []
    for key, items in sorted(conflicts.items()):
        if key in decided:
            continue
        unresolved.append(key)
        for area, number, _, value in items:
            errors.append(f'conflict {key}: {area}:{number} sets {json.dumps(value, ensure_ascii=False)[:120]}')

    if errors:
        print('\n'.join(errors))
        print(f'{len(errors)} error(s); nothing applied')
        # still print the dry-run summary header so the conflicts can be decided
        if not args.apply:
            state['dryrun'] = cur_sha
            write_json(STATE, state)
        return 1

    # ================================================================ apply in memory
    counts = collections.defaultdict(lambda: collections.Counter())
    changed_ops = collections.defaultdict(lambda: collections.Counter())

    def blank(record):
        full = {f: record.get(f) for f in FIELDS}
        for f in LIST_FIELDS:
            if full[f] is None:
                full[f] = []
        full['written_by'] = full.get('written_by') or {'from': None, 'to': None, 'option': None}
        return full

    for nid, (area, op) in sorted(new_records.items()):
        record = rewrite(op['record'])
        record['id'] = new_map[nid]
        if record['id'] in cases:
            continue
        cases[record['id']] = blank(record)
        counts[area]['new'] += 1
        changed_ops[area]['new'] += 1
        log.add('New cases', f'- {nid} -> {record["id"]} ({area}): {record["name"][:110]}')

    def set_field(cid, field, value, area):
        before = cases[cid].get(field)
        if before != value:
            cases[cid][field] = value
            changed_ops[area]['set'] += 1
        counts[area]['set'] += 1

    moved_citations = []
    for area, number, op in ops:
        if op['op'] != 'set':
            continue
        cid = res(op['id'])
        field = op['field']
        value = rewrite(op['value'])
        key = f'{cid}|{field}'
        if key in decided:
            decision = decided[key]
            if 'value' in decision:
                value = decision['value']
            else:
                winner = decision['take']
                chosen = [i for i in conflicts[key] if i[0] == winner]
                value = chosen[-1][3]
        set_field(cid, field, value, area)

    for area, number, op in ops:
        if op['op'] != 'append':
            continue
        cid = res(op['id'])
        field = op['field']
        value = rewrite(op['value'])
        values = value if isinstance(value, list) else [value]
        counts[area]['append'] += 1
        if field not in LIST_FIELDS:
            old = cases[cid].get(field) or ''
            if value not in old:
                cases[cid][field] = (old + ' ' + value).strip()
                changed_ops[area]['append'] += 1
            continue
        for item in values:
            existing = cases[cid][field] or []
            if field == 'source':
                have = {(s.get('kind'), s.get('ref'), s.get('at')) for s in existing}
                if (item.get('kind'), item.get('ref'), item.get('at')) in have:
                    continue
            elif item in existing:
                continue
            cases[cid][field] = existing + [item]
            changed_ops[area]['append'] += 1

    retired_now = []
    for area, number, op in ops:
        if op['op'] != 'retire':
            continue
        cid = res(op['id'])
        record = cases[cid]
        counts[area]['retire'] += 1
        reason = op['reason'].strip()
        if record['status'] == 'retired':
            continue
        record['status'] = 'retired'
        note = record.get('notes') or ''
        core = re.sub(r'^Retired:\s*', '', reason).rstrip('.')
        if note.startswith('Retired'):
            pass
        elif core and core in note:
            record['notes'] = 'Retired: ' + note
        else:
            record['notes'] = f'Retired: {core}.' + (' ' + note if note else '')
        retired_now.append((area, cid, core))
        changed_ops[area]['retire'] += 1
        log.add('Retirements', f'- {cid} ({area}): {core[:200]}')

    # ---- since: spelling, clamp, free text moved to a citation
    for cid, record in sorted(cases.items()):
        before = record.get('since')
        if isinstance(before, str) and len(parse_all(before)) > 1 and before not in decisions.get('multi_release_ok', []):
            log.add('since text naming several releases (first one taken; review)', f'- {cid}: {before[:200]!r}')
        value, moved = normalise_since(before)
        if value != before:
            record['since'] = value
            why = 'clamped to the cut-off' if value == CLAMP else 'respelled'
            log.add('since normalised', f'- {cid}: {before!r} -> {value!r} ({why})')
        if moved:
            ref = moved if len(moved) < 400 else moved[:400]
            if not any(s.get('ref') == ref for s in record['source']):
                record['source'] = record['source'] + [{'kind': 'history', 'ref': ref, 'at': 'v7.3'}]
                moved_citations.append(cid)
                log.add('since normalised', f'- {cid}: free text moved into a source entry')

    # ---- references to retired cases
    retired = {i for i, r in cases.items() if r['status'] == 'retired'}
    redirects = decisions.get('retired_redirects', {})
    for cid, record in sorted(cases.items()):
        for field in ('interacts_with',):
            new = []
            for ref in record[field]:
                if ref in retired and cid not in retired:
                    target = redirects.get(ref)
                    if target and target != cid and target not in new:
                        new.append(target)
                        log.add('References to retired cases', f'- {cid}.{field}: {ref} -> {target}')
                    else:
                        log.add('References to retired cases', f'- {cid}.{field}: removed {ref}')
                else:
                    new.append(ref)
            record[field] = new
        for field in ('requires', 'excludes'):
            new = []
            for entry in record[field]:
                if isinstance(entry, dict) and entry.get('case') in retired and cid not in retired:
                    target = redirects.get(entry['case'])
                    if target:
                        new.append({'case': target})
                        log.add('References to retired cases', f'- {cid}.{field}: {entry["case"]} -> {target}')
                    else:
                        log.add('References to retired cases', f'- {cid}.{field}: removed {entry["case"]}')
                else:
                    new.append(entry)
            record[field] = new
        for field in ('supersedes', 'superseded_by'):
            if record.get(field) in retired and cid not in retired:
                log.add('References to retired cases', f'- {cid}.{field}: removed {record[field]}')
                record[field] = None
        if cid in record['interacts_with']:
            record['interacts_with'] = [r for r in record['interacts_with'] if r != cid]

    # ---- supersedes / superseded_by to the English direction
    flip_report = normalise_links(cases, decisions, log)

    # ---- reverse interacts_with links
    added = 0
    for cid, record in sorted(cases.items()):
        if cid in retired:
            continue
        for ref in list(record['interacts_with']):
            other = cases.get(ref)
            if other is None or ref in retired:
                continue
            if cid not in other['interacts_with']:
                other['interacts_with'] = sorted(other['interacts_with'] + [cid])
                added += 1
                log.add('Reverse interacts_with links', f'- {ref} += {cid}')
    log.add('Reverse interacts_with links', f'(added {added})')

    # ---- dangling references
    for cid, record in sorted(cases.items()):
        for field in ('interacts_with', 'supersedes', 'superseded_by'):
            refs = record[field] if isinstance(record[field], list) else [record[field]]
            for ref in refs:
                if ref and ref not in cases:
                    log.add('Dangling references', f'- {cid}.{field}: {ref} is not a case')
        for field in ('requires', 'excludes'):
            for entry in record[field]:
                if isinstance(entry, dict) and 'case' in entry and entry['case'] not in cases:
                    log.add('Dangling references', f'- {cid}.{field}: {entry["case"]} is not a case')

    # ---- conflicts report
    for key, items in sorted(conflicts.items()):
        decision = decided[key]
        values = '; '.join(f'{a}:{json.dumps(v, ensure_ascii=False)[:90]}' for a, _, _, v in items)
        log.add('Conflicts and decisions',
                f'- {key}: {values}\n  decision: {json.dumps(decision.get("value", decision.get("take")), ensure_ascii=False)[:120]}'
                f' - {decision.get("reason", "")}')
    for key, decision in sorted(decided.items()):
        if key not in conflicts and key in {f'{c}|{f}' for (c, f) in setters}:
            log.add('Conflicts and decisions', f'- {key}: decision overrides a patch value that conflicts with the decided rule: '
                    f'{json.dumps(decision.get("value"), ensure_ascii=False)[:120]} - {decision.get("reason", "")}')
    log.add('Conflicts and decisions', f'(conflicts between patches: {len(conflicts)}; decisions applied in this run: {sum(1 for k in decided if k in {f'{c}|{f}' for (c, f) in setters})})')
    for item in notes['same-patch repeated set (last wins)']:
        log.add('Conflicts and decisions', f'- same patch sets twice (last wins): {item}')

    # ---- not-covered lines for retired not-covered cases
    nc_lines = []
    for area, cid, core in retired_now:
        if core.lower().startswith('not covered') or core.lower().startswith('no path'):
            nc_lines.append((cid, decisions.get('not_covered_lines', {}).get(cid, core)))

    # ---- ledger
    ledger, ledger_log = apply_ledger(ledger, ledger_ops, new_map, cases, decisions)
    for line in ledger_log:
        log.add('Ledger rows changed', line)

    # ================================================================ report
    per_area = []
    for area in sorted(counts):
        c = counts[area]
        e = changed_ops[area]
        per_area.append(f'| {area} | {c["set"]} ({e["set"]}) | {c["append"]} ({e["append"]}) | {c["new"]} | {c["retire"]} |')
    header = ['| Area | set (changed) | append (changed) | new | retire |', '|---|---|---|---|---|']
    log.sections['Ops applied per area'] = ['Counts are ops read; the figure in brackets is how many changed the record.', ''] + header + per_area
    log.sections.move_to_end('Ops applied per area', last=False)

    changed_cases = [i for i, r in cases.items() if original.get(i) != json.dumps(r, sort_keys=True)]
    summary = [f'cases: {len(original)} -> {len(cases)}; records changed or added: {len(changed_cases)}',
               f'patch files pending: {", ".join(os.path.basename(f) for f in pending) or "none"}',
               f'new ids: {len(new_records)}; retired now: {len(retired_now)}; conflicts decided: {len(conflicts)}',
               f'ledger rows: {len(read_jsonl(LEDGER))} -> {len(ledger)}; ledger ops applied: {len(ledger_ops)}',
               f'invariant leads: {len(leads_rows)}']
    print('\n'.join(summary))
    print(log.render())

    if not args.apply:
        state['dryrun'] = cur_sha
        write_json(STATE, state)
        print('dry run only; nothing written but the dry-run hash.')
        return 0

    # ================================================================ write
    out = [cases[i] for i in sorted(cases)]
    write_jsonl(CASES, out)
    write_jsonl(LEDGER, ledger)
    write_leads(leads_rows)
    if nc_lines:
        write_not_covered(nc_lines)
    for path in pending:
        state['patches'][state_key(path)] = sha(path)
    for _, _, _, key in ledger_ops:
        state['ledger_ops'].append(key)
    state['new_ids'] = new_map
    state['runs'] = state.get('runs', 0) + 1
    state.pop('dryrun', None)
    state['cases_sha'] = sha(CASES)
    write_json(STATE, state)

    text = '# Patch merge log\n\n' if state['runs'] == 1 else ''
    text += f'# Run {state["runs"]}\n\n' + '\n'.join(f'- {line}' for line in summary) + '\n\n' + log.render() + '\n'
    if flip_report:
        text += '\n'
    check_text = ''
    if not args.no_checks:
        check_text = run_checks()
    mode = 'w' if state['runs'] == 1 else 'a'
    with open(LOG, mode, encoding='utf-8', newline='\n') as handle:
        handle.write(text + check_text)
    print(f'applied; log: {os.path.relpath(LOG, ROOT)}')
    return 0


# ---------------------------------------------------------------- supersedes / superseded_by

def release_order(value):
    parsed = parse_since(value) if isinstance(value, str) else None
    if parsed:
        return parsed[0], parsed[1]
    return None


def past_score(record):
    """Evidence that a case is the past form: (strength, reason)."""
    to = (record.get('written_by') or {}).get('to')
    if to:
        return 2, 'written_by.to set'
    text = f"{record.get('name', '')} {record.get('notes', '')}".lower()
    if record.get('name', '').lower().startswith('past form') or 'past form' in text:
        return 1, 'named a past form'
    return 0, ''


def normalise_links(cases, decisions, log):
    forced = decisions.get('supersedes_pairs', {})
    pairs = {}
    for cid, record in cases.items():
        for field in ('supersedes', 'superseded_by'):
            other = record.get(field)
            if other and other in cases:
                pairs.setdefault(tuple(sorted((cid, other))), []).append((cid, field))
    flipped, flagged, multi = [], [], []
    plan = []
    for (a, b), uses in sorted(pairs.items()):
        key = f'{a}|{b}'
        votes = collections.Counter()      # who the workers' fields make the past form, read in the English direction
        for cid, field in uses:
            other = b if cid == a else a
            votes[other if field == 'supersedes' else cid] += 1
        past = None
        why = ''
        sa, ra = past_score(cases[a])
        sb, rb = past_score(cases[b])
        if key in forced:
            past, why = forced[key]['past'], 'decision: ' + forced[key].get('reason', '')
        elif sa != sb and max(sa, sb) == 2:
            past, why = (a, f'{a}: {ra}') if sa > sb else (b, f'{b}: {rb}')
        else:
            guess, basis = None, ''
            if sa != sb:
                guess, basis = (a, f'{a}: {ra}') if sa > sb else (b, f'{b}: {rb}')
            else:
                ka, kb = release_order(cases[a].get('since')), release_order(cases[b].get('since'))
                if ka and kb and ka[0] == kb[0] and ka[1] != kb[1]:
                    guess, basis = (a if ka[1] < kb[1] else b), 'older since'
                elif cases[a].get('since') == CLAMP and kb:
                    guess, basis = a, f'older since ({CLAMP})'
                elif cases[b].get('since') == CLAMP and ka:
                    guess, basis = b, f'older since ({CLAMP})'
            unanimous = votes.most_common(1)[0][0] if len(votes) == 1 else None
            if guess and unanimous and guess != unanimous:
                flagged.append((a, b, uses, f'{basis} says {guess} is the past form, the workers fields say {unanimous}'))
                continue
            if guess:
                past, why = guess, basis + (' and the workers agree' if unanimous else '')
            elif unanimous:
                past, why = unanimous, 'workers agree on the direction (no written_by.to or since evidence)'
        if past is None:
            flagged.append((a, b, uses, 'no evidence'))
            continue
        current = b if past == a else a
        wrong = any((field == 'supersedes' and cid == past) or (field == 'superseded_by' and cid == current)
                    for cid, field in uses)
        plan.append((past, current, why, wrong))
    # clear every link of the pairs we normalise, then write the English direction
    touched = set()
    for past, current, _, _ in plan:
        touched.update((past, current))
    for cid in touched:
        cases[cid]['_old'] = (cases[cid].get('supersedes'), cases[cid].get('superseded_by'))
        cases[cid]['supersedes'] = None
        cases[cid]['superseded_by'] = None
    for past, current, why, wrong in sorted(plan):
        if cases[past]['superseded_by'] and cases[past]['superseded_by'] != current:
            multi.append(f'{past} is superseded by {cases[past]["superseded_by"]} and {current}: only the first is recorded')
        elif cases[current]['supersedes'] and cases[current]['supersedes'] != past:
            # a second predecessor: the field holds one ID, so the link stays reciprocal (check_refs.py) by naming the second
            # predecessor in the current case's notes and leaving its own superseded_by empty
            multi.append(f'{current} supersedes {cases[current]["supersedes"]} and {past}: only the first is a field link, '
                         f'{past} is named in the notes of {current}')
            note = cases[current].get('notes') or ''
            if past not in note:
                cases[current]['notes'] = (note + ' ' if note else '') +                     f'Also supersedes {past} (the `supersedes` field holds one ID, so only {cases[current]["supersedes"]} is linked there).'
        else:
            cases[past]['superseded_by'] = current
            cases[current]['supersedes'] = past
        if wrong:
            flipped.append(f'- {current} supersedes {past} (flipped from the worker direction; evidence: {why})')
        else:
            log.add('supersedes / superseded_by direction', f'- ok {current} supersedes {past} ({why})')
    for cid in touched:
        cases[cid].pop('_old', None)
    for line in flipped:
        log.add('supersedes / superseded_by direction', line)
    for a, b, uses, reason in flagged:
        log.add('supersedes / superseded_by direction',
                f'- FLAGGED {a} / {b}: {reason}; links left as written {uses}')
    for line in multi:
        log.add('supersedes / superseded_by direction', f'- single-valued field: {line}')
    return flipped


# ---------------------------------------------------------------- ledger

TOKEN = re.compile(r'(?<![\w.])v?(\d+\.\d+(?:\.\d+)?)(?:-rc\d+)?(?![\w.]*\d)')


def tokens(versions):
    if not isinstance(versions, str):
        return set()
    return {m.group(1) for m in TOKEN.finditer(versions)}


def merge_rows(base, other):
    merged = json.loads(json.dumps(base))
    for case in other.get('cases', []):
        if case not in merged['cases']:
            merged['cases'].append(case)
    have = {(s.get('kind'), s.get('ref'), s.get('at')) for s in merged['source']}
    for src in other.get('source', []):
        if (src.get('kind'), src.get('ref'), src.get('at')) not in have:
            merged['source'].append(src)
    return merged


def same_fact(a, b):
    """Rows that state the same fact: one's versions are contained in the other's, or the text is the same."""
    ta, tb = tokens(a.get('versions')), tokens(b.get('versions'))
    similar = difflib.SequenceMatcher(None, a.get('what', ''), b.get('what', '')).ratio() >= 0.8 or \
        set(a.get('cases', [])) == set(b.get('cases', [])) and set(a.get('cases', []))
    if not similar:
        return False
    if (a.get('status') == 'dropped') != (b.get('status') == 'dropped'):
        return False
    if not ta and not tb:
        return a.get('what') == b.get('what')
    return ta <= tb or tb <= ta


def combine(rows):
    """Merge rows of one replacement group; returns (list of rows, descriptions)."""
    out, notes = [], []
    for row in rows:
        placed = False
        for index, have in enumerate(out):
            if same_fact(have, row):
                ta, tb = tokens(have.get('versions')), tokens(row.get('versions'))
                base, other = (have, row)
                if len(tb) > len(ta) or (len(tb) == len(ta) and len(row.get('source', [])) > len(have.get('source', []))):
                    base, other = row, have
                out[index] = merge_rows(base, other)
                notes.append('merged')
                placed = True
                break
        if not placed:
            out.append(json.loads(json.dumps(row)))
    return out, notes


def apply_ledger(ledger, ops, new_map, cases, decisions):
    log = []
    if not ops:
        return ledger, log

    def rw(row):
        text = json.dumps(row, ensure_ascii=False)
        return json.loads(NEWREF.sub(lambda m: new_map.get(m.group(0), m.group(0)), text))

    original = list(ledger)
    groups = collections.OrderedDict()   # original index -> [(area, row)]
    additions = []
    for area, number, op, key in ops:
        row = rw(op['row'])
        match = op.get('match')
        if not match:
            additions.append((area, row))
            continue
        hits = [i for i, r in enumerate(original) if all(r.get(k) == v for k, v in match.items())]
        if len(hits) != 1:
            done = [i for i, r in enumerate(original) if r.get('what') == row.get('what')]
            if done:
                log.append(f'- {area}#{number}: match found no row but a row with the same `what` exists; kept it')
                continue
            log.append(f'- {area}#{number}: ERROR match hit {len(hits)} rows: {json.dumps(match, ensure_ascii=False)[:100]}')
            continue
        groups.setdefault(hits[0], []).append((area, row))

    result = []
    for index, row in enumerate(original):
        if index not in groups:
            result.append(row)
            continue
        items = groups[index]
        rows = [r for _, r in items]
        verified = [r for r in rows if r.get('status') != 'dropped']
        dropped = [r for r in rows if r.get('status') == 'dropped']
        use = verified if verified else dropped
        combined, notes = combine(use)
        areas = ','.join(sorted({a for a, _ in items}))
        what = (row.get('what') or '')[:70]
        for r in dropped if verified else []:
            log.append(f'- row {index} ({what}): a drop from another area is overridden by a verified replacement')
        status = row.get('status')
        if len(combined) == 1:
            result.append(combined[0])
            if len(items) > 1:
                log.append(f'- row {index} ({what}): replaced by {len(items)} area rows ({areas}) merged into one')
            else:
                log.append(f'- row {index} ({what}): {status} -> {combined[0].get("status")} ({areas})')
        else:
            result.extend(combined)
            log.append(f'- row {index} ({what}): replaced by {len(combined)} rows from {areas}; versions differ, kept apart')
    for area, row in additions:
        merged = False
        for index, have in enumerate(result):
            if same_fact(have, row) and difflib.SequenceMatcher(None, have.get('what', ''), row.get('what', '')).ratio() >= 0.9:
                result[index] = merge_rows(have, row)
                log.append(f'- addition from {area} ({row.get("what", "")[:70]}) duplicates an existing row; merged')
                merged = True
                break
        if not merged:
            result.append(row)
            log.append(f'- addition from {area}: {row.get("what", "")[:90]}')
    log.append(f'(ledger rows {len(original)} -> {len(result)})')
    return result, log


# ---------------------------------------------------------------- side outputs

def write_leads(rows):
    seen, out = set(), []
    for row in rows:
        key = (row.get('from'), row.get('rule'))
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    write_jsonl(LEADS, [r for r in out if not str(r.get('from', '')).startswith('INTERACT-')])
    write_jsonl(LEADS_INTERACT, [r for r in out if str(r.get('from', '')).startswith('INTERACT-')])


def write_not_covered(lines):
    with open(NOTCOVERED, encoding='utf-8') as handle:
        text = handle.read()
    heading = '## Cases retired as not covered'
    body = []
    for cid, core in lines:
        if cid in text:
            continue
        body.append(f'- {cid}: {core}')
    if not body:
        return
    if heading not in text:
        text = text.rstrip('\n') + f'\n\n{heading}\n\nRetired by the wave-2 patch merge: no code in the pinned sources reads or writes the form.\n\n'
    else:
        text = text.rstrip('\n') + '\n'
    text += '\n'.join(body) + '\n'
    with open(NOTCOVERED, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def run_checks():
    out = ['\n## Tool outputs\n']
    commands = [
        ('lint-catalog.py', [sys.executable, os.path.join(ROOT, 'tools', 'corpus', 'common', 'lint-catalog.py'), CASES]),
        ('anchors/check_map.py', [sys.executable, os.path.join(ROOT, 'tools', 'corpus', 'ext4', 'anchors', 'check_map.py')]),
        ('coverage.py', [sys.executable, os.path.join(ROOT, 'tools', 'corpus', 'ext4', 'coverage.py')]),
    ]
    for name, command in commands:
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
        text = (result.stdout or '') + (result.stderr or '')
        lines = text.splitlines()
        for number, line in enumerate(lines):
            if line.startswith('## Unmatched references'):
                lines = lines[:number] + [f'## Unmatched references: {len(lines) - number - 2} lines, see work/coverage/coverage.log.md'] + lines[-1:]
                break
        out.append(f'### {name} (exit {result.returncode})\n')
        out.append('```')
        out.extend(lines[:400])
        if len(lines) > 400:
            out.append(f'... {len(lines) - 400} more lines')
        out.append('```\n')
    return '\n'.join(out)


if __name__ == '__main__':
    sys.exit(main())
