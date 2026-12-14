#!/usr/bin/env python3
"""Build local trial dictionaries using exact, pinned record-level overrides."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OPERATIONS = {'quarantine_confirmed_malformed', 'replace_code', 'exclude_from_modern_core', 'route_to_extension_pending', 'quarantine_suspect_form'}

BASELINE_POLICY = {'traditional':'luna', 'simplified':'ice',
                   'cross_baseline_replacement':False, 'comparison_use':'review_only',
                   'automatic_script_conversion':False, 'cross_baseline_weight_merge':False}


def validate_baselines(config):
    if config.get('schema_version')!=2 or config.get('superseded_by'):
        raise ValueError('Use the current schema-2 baseline-aware override configuration')
    if config.get('baseline_policy')!=BASELINE_POLICY:
        raise ValueError('Luna traditional / Ice simplified baselines must remain independent')
    inputs = {x['package']:x for x in config['inputs']}
    for item in inputs.values():
        if item.get('baseline') not in ('traditional','simplified') or BASELINE_POLICY[item['baseline']]!=item['source']:
            raise ValueError('Input source does not match its baseline')
        if not re.fullmatch(r'[a-z][a-z0-9_]*', item['package']):
            raise ValueError('Invalid package name')
    active_ids = {x['id'] for x in config['changes']}
    if active_ids.intersection(x['id'] for x in config.get('deferred_changes', [])):
        raise ValueError('Deferred override cannot also be active')
    for change in config['changes']:
        item = inputs.get(change['package'])
        if not item or change.get('baseline')!=item['baseline']:
            raise ValueError('Override targets a different baseline')
        if not any(item['baseline'] in e.get('supports_baselines', []) for e in change['evidence']):
            raise ValueError('Override lacks evidence applicable to its own baseline')



def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def contained_path(root, value):
    path = (root/value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes repository: '+str(value))
    return path


def check_file(root, value, expected):
    path = contained_path(root, value)
    if not path.is_file() or sha(path) != expected:
        raise ValueError('Pinned input changed: '+str(value))
    return path


def fields(line):
    parts = line.split('\t')
    if len(parts) not in (2, 3):
        raise ValueError('Expected text, code and optional weight')
    return dict(zip(('text', 'code', 'weight'), parts+[''] if len(parts)==2 else parts))


def transform(text, package, changes):
    """Return lines, source/output mapping, parked records and applied events."""
    lines = text.splitlines()
    try:
        delimiter = lines.index('...')
    except ValueError as exc:
        raise ValueError('Dictionary header delimiter missing') from exc
    if sum(line.startswith('name:') for line in lines[:delimiter]) != 1:
        raise ValueError('Expected exactly one dictionary name')
    originals = {n: fields(line) for n, line in enumerate(lines, 1)
                 if n>delimiter+1 and line and not line.startswith('#')}
    by_line = {}
    for change in changes:
        n = change['input_line']
        if change['package']!=package or change['record_id']!=f'{package}:{n}':
            raise ValueError('Record identity mismatch')
        if n in by_line:
            raise ValueError('Overlapping overrides')
        if originals.get(n) != change['expected']:
            raise ValueError('Original fields mismatch: '+change['record_id'])
        if change['review']['status']!='accepted_for_local_trial' or not change['evidence']:
            raise ValueError('Override has no accepted review/evidence')
        if change['operation'] not in OPERATIONS:
            raise ValueError('Unknown override operation')
        if change['operation']=='replace_code':
            new = change.get('new_code', '')
            if not re.fullmatch(r'[a-z]+(?: [a-z]+)*', new) or new==change['expected']['code']:
                raise ValueError('Invalid or unchanged replacement code')
            if len(new.split()) != len(change['expected']['code'].split()):
                raise ValueError('Replacement changes syllable count')
        elif change['operation']=='quarantine_confirmed_malformed':
            if change['review'].get('finding')!='confirmed_error' or not change.get('verified_reference_form'):
                raise ValueError('Confirmed malformed quarantine requires verified reference form and confirmed-error evidence')
        elif change['operation']=='quarantine_suspect_form':
            if not change.get('retained_records') or change.get('retained_record_ids'):
                raise ValueError('Form quarantine requires exact retained_records')
        elif not change.get('retained_record_ids'):
            raise ValueError('Routing requires an existing retained reading')
        by_line[n] = change
    for change in changes:
        for rid in change.get('retained_record_ids', []):
            pkg, number = rid.rsplit(':', 1)
            n = int(number)
            if pkg!=package or n not in originals or n in by_line or originals[n]['text']!=change['expected']['text']:
                raise ValueError('Retained reading does not match an unchanged source record')
    for change in changes:
        if change['operation']!='quarantine_suspect_form':
            continue
        for retained in change['retained_records']:
            pkg, number = retained['record_id'].rsplit(':', 1)
            n = int(number)
            if (pkg!=package or n not in originals or n in by_line
                    or originals[n]!=retained['expected']
                    or originals[n]['text']==change['expected']['text']):
                raise ValueError('Form quarantine must retain an exact unchanged different form in its own package')
    # Check collisions before exporting. Duplicate sources must never be silently summed.
    before = Counter((r['text'], r['code']) for r in originals.values())
    after = before.copy()
    for change in changes:
        old = change['expected']
        after[(old['text'], old['code'])] -= 1
        if change['operation']=='replace_code':
            after[(old['text'], change['new_code'])] += 1
    if any(count>1 and count>before[pair] for pair,count in after.items()):
        raise ValueError('Override creates a duplicate text/code pair; explicit merge required')
    output = ['# Wahoo local trial: only listed overrides reviewed; other entries remain pending.',
              '# See build-manifest.json and record-map.tsv; source notices are preserved.']
    mappings, parked, events = [], [], []
    for number,line in enumerate(lines, 1):
        change = by_line.get(number)
        if change:
            event = {'change_id':change['id'], 'record_id':change['record_id'],
                     'operation':change['operation'], 'before':change['expected'],
                     'upstream_path':change['upstream_path'], 'upstream_line':change['upstream_line']}
            if change['operation']!='replace_code':
                parked.append({**event, 'scope':change['scope'], 'status':('confirmed_error' if change['review'].get('finding')=='confirmed_error' else 'pending_specialized_review')})
                events.append({**event, 'output_line':None})
                continue
            parts = line.split('\t')
            parts[1] = change['new_code']
            line = '\t'.join(parts)
            event.update(after=fields(line), output_line=len(output)+1)
            events.append(event)
        if number<=delimiter+1 and line.startswith('name:'):
            line = 'name: wahoo_trial_'+package.removeprefix('wahoo_')
        output.append(line)
        if number in originals:
            mappings.append((len(output), f'{package}:{number}', change['id'] if change else ''))
    return '\n'.join(output)+'\n', mappings, parked, events, len(originals)


def validate_user_exclusions(root, config, policy):
    """Validate user non-admission decisions independently of linguistic corrections."""
    if policy.get('schema') != 'wahoo-exact-user-exclusions-v1':
        raise ValueError('Unknown user exclusion schema')
    if not policy.get('authorization', {}).get('instruction'):
        raise ValueError('User exclusion requires explicit authorization')
    inputs = {x['package']: x for x in config['inputs']}
    seen = set()
    active = {x['record_id'] for x in config['changes']}
    for c in policy['changes']:
        item = inputs.get(c['package'])
        if (not item or c['baseline'] != item['baseline'] or c['source'] != item['source']
                or c['source_dictionary'] != item['dictionary']
                or c['source_dictionary_sha256'] != item['sha256']):
            raise ValueError('User exclusion input or baseline mismatch')
        rid = c['record_id']
        if (c['operation'] != 'exclude_by_user_decision' or rid in seen or rid in active
                or rid != f"{c['package']}:{c['source_line']}"):
            raise ValueError('Invalid, overlapping or unknown user exclusion')
        seen.add(rid)
    for package in {c['package'] for c in policy['changes']}:
        item = inputs[package]
        path = check_file(root, item['dictionary'], item['sha256'])
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        delimiter = lines.index('...') + 1
        for c in (x for x in policy['changes'] if x['package'] == package):
            n = c['source_line']
            if n <= delimiter or n > len(lines) or fields(lines[n-1]) != c['expected']:
                raise ValueError('User exclusion original fields mismatch')


def exclude_user_records(text, mapping, changes):
    """Remove exact original IDs, retaining every other line and its mapping."""
    selected = {c['record_id']: c for c in changes}
    by_id = {row[1]: row for row in mapping}
    if not selected.keys() <= by_id.keys():
        raise ValueError('User exclusion record absent from transformed dictionary')
    lines = text.splitlines()
    removed = set()
    for rid, c in selected.items():
        n = by_id[rid][0]
        if fields(lines[n-1]) != c['expected']:
            raise ValueError('User exclusion transformed fields mismatch')
        removed.add(n)
    renumber, output = {}, []
    for n, line in enumerate(lines, 1):
        if n not in removed:
            output.append(line)
            renumber[n] = len(output)
    maps = [(renumber[n], rid, change) for n, rid, change in mapping if n not in removed]
    return '\n'.join(output)+'\n', maps


def build(root, overrides, destination, user_exclusions=None):
    root = root.resolve()
    destination = destination.resolve()
    reports = (root/'reports').resolve()
    if destination==reports or not destination.is_relative_to(reports):
        raise ValueError('Output must be a child directory of local reports/')
    if destination.exists():
        raise ValueError('Output already exists; choose a new directory')
    config = read_json(overrides)
    validate_baselines(config)
    if user_exclusions is None:
        default_exclusions = root/'quality/wahoo-user-exclusions-v1.json'
        user_exclusions = default_exclusions if default_exclusions.is_file() else None
    exclusion_policy = read_json(user_exclusions) if user_exclusions else None
    exclusion_hash = sha(user_exclusions) if user_exclusions else None
    if exclusion_policy is not None:
        validate_user_exclusions(root, config, exclusion_policy)
    packages = {x['package'] for x in config['inputs']}
    if len(packages)!=len(config['inputs']):
        raise ValueError('Duplicate input packages')
    if len({c['id'] for c in config['changes']})!=len(config['changes']):
        raise ValueError('Duplicate change identifiers')
    if any(c['package'] not in packages for c in config['changes']):
        raise ValueError('Unknown change package')
    checked = []
    for item in config['inputs']:
        checked.append((check_file(root,item['dictionary'],item['sha256']),item['sha256']))
        for path_key,hash_key in [('provenance','provenance_sha256'),('manifest','manifest_sha256')]:
            if path_key in item:
                checked.append((check_file(root,item[path_key],item[hash_key]),item[hash_key]))
    # Include the pinned essay dependency when the real repository has a baseline lock.
    essay = None
    if (root/'sources.lock.json').exists():
        locks = read_json(root/'sources.lock.json')['sources']
        essay_lock = next(x for x in locks if x['id']=='essay')
        essay = check_file(root, essay_lock['file'], essay_lock['sha256'])
        checked.append((essay, essay_lock['sha256']))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.wahoo-trial-', dir=destination.parent) as temporary:
        stage = Path(temporary)/'result'
        stage.mkdir()
        events, parked, outputs = [], [], []
        for item in config['inputs']:
            package = item['package']
            selected = [c for c in config['changes'] if c['package']==package]
            text = (root/item['dictionary']).read_text(encoding='utf-8-sig')
            result, mapping, routed, applied, count = transform(text,package,selected)
            excluded = [c for c in exclusion_policy['changes'] if c['package']==package] if exclusion_policy else []
            if excluded:
                result, mapping = exclude_user_records(result, mapping, excluded)
                new_lines = {rid: n for n, rid, _ in mapping}
                for event in applied:
                    if event['output_line'] is not None:
                        event['output_line'] = new_lines[event['record_id']]
            folder = stage/package
            folder.mkdir()
            name = 'wahoo_trial_'+package.removeprefix('wahoo_')+'.dict.yaml'
            dictionary = folder/name
            dictionary.write_text(result,encoding='utf-8',newline='\n')
            with (folder/'record-map.tsv').open('w',encoding='utf-8',newline='') as stream:
                writer = csv.writer(stream,delimiter='\t',lineterminator='\n')
                writer.writerow(('output_line','original_record_id','change_id'))
                writer.writerows(mapping)
            # Keep notices local to each source package.
            source_dir = (root/item['dictionary']).parent
            for filename in ('NOTICE.md','LICENSE','AUTHORS'):
                if (source_dir/filename).is_file():
                    (folder/filename).write_bytes((source_dir/filename).read_bytes())
            if item['source']=='luna' and essay:
                (folder/'essay.txt').write_bytes(essay.read_bytes())
            outputs.append({'package':package,'baseline':item['baseline'],'dictionary':package+'/'+name,'sha256':sha(dictionary),
                            'input_records':count,'output_records':len(mapping),'routed_records':len(routed),
                            'excluded_records':len(excluded), 'map_sha256':sha(folder/'record-map.tsv')})
            events.extend(applied)
            parked.extend(routed)
        assert len(events)==len(config['changes'])
        for path,expected in checked:
            if sha(path)!=expected:
                raise ValueError('Input changed during build: '+str(path))
        for name,value in [('applied-overrides.json',events),('parked-records.json',parked),('used-overrides.json',config)]:
            write_json(stage/name,value)
        manifest={'override_version':config['version'],'override_sha256':sha(overrides),'inputs':config['inputs'],
                  'baseline_policy':config['baseline_policy'],'outputs':outputs,'applied_changes':len(events),'routed_records':len(parked),
                  'quality_status':'Trial only. Unchanged entries remain pending. No cross-source merge or weight normalization.'}
        if exclusion_policy is not None:
            if sha(user_exclusions) != exclusion_hash:
                raise ValueError('User exclusion configuration changed during build')
            write_json(stage/'used-user-exclusions.json', exclusion_policy)
            write_json(stage/'excluded-records.json', exclusion_policy['changes'])
            manifest['user_exclusions'] = {'configuration':'used-user-exclusions.json',
                'sha256':exclusion_hash, 'operation':'exclude_by_user_decision',
                'records':'excluded-records.json'}
        write_json(stage/'build-manifest.json',manifest)
        profiles = {baseline:{'source':source,'dictionaries':[x['dictionary'] for x in outputs if x['baseline']==baseline]}
                    for baseline,source in [('traditional','luna'),('simplified','ice')]}
        write_json(stage/'baseline-profiles.json',profiles)
        (stage/'README.md').write_text('# 本地修正试验构建\n\n只应用used-overrides.json中的精确记录变更，其余候选仍待审。\n\n'
            '朙月为繁体基线，雾凇为简体基线，互不替代，不自动转换原字形。baseline-profiles.json分别列出两条线的包。\n\n'
            '各来源分目录输出，不合并权重。record-map.tsv逐条映射到原始输入行；'
            'applied-overrides.json保存修改前后；parked-records.json保留分流原记录。\n\n'
            '来源许可沿用各包声明，构建清单记录锁定版本。此目录仅本地保存，禁止上传报告和审校材料。'
            '尚未接入输入法或验证实际候选排序；正式dist没有变化。\n',encoding='utf-8')
        if destination.exists():
            raise ValueError('Output appeared during build; refusing overwrite')
        stage.rename(destination)
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overrides',type=Path,default=ROOT/'quality/wahoo-overrides-v2.json')
    parser.add_argument('--user-exclusions',type=Path,help='Exact user exclusions; defaults to quality/wahoo-user-exclusions-v1.json when present')
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    try:
        result=build(ROOT,args.overrides,args.output_dir,args.user_exclusions)
    except (ValueError,KeyError,OSError,StopIteration) as exc:
        parser.exit(1,'ERROR: '+str(exc)+'\n')
    print(json.dumps({'applied_changes':result['applied_changes'],'routed_records':result['routed_records'],
                      'output_records':sum(x['output_records'] for x in result['outputs'])},ensure_ascii=False))
