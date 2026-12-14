#!/usr/bin/env python3
"""Build independent raw-baseline review queues; comparisons never become edits."""
import argparse
from collections import Counter
from contextlib import closing
import copy
from importlib.metadata import version
import json
from pathlib import Path
import sqlite3
import tempfile

import scan_quality as scanner
import build_reviewed_trial as trial

ROOT = Path(__file__).resolve().parents[1]
BASELINES = {'traditional':'luna', 'simplified':'ice'}
CROSS_FLAGS = {'source_readings_disjoint','source_readings_differ'}


def save(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def annotate_queues(folder, actions):
    """Annotate existing decisions without changing raw findings or approval state."""
    for name in ('p0-queue.jsonl','p1-queue.jsonl','p2-queue.jsonl','review-start.jsonl'):
        path = folder/name
        temporary = folder/(name+'.annotated')
        with path.open(encoding='utf-8') as inp, temporary.open('w',encoding='utf-8',newline='\n') as out:
            for line in inp:
                group = json.loads(line)
                found = []
                for record in group['records']:
                    action = actions.get(record['record_id'])
                    if action:
                        record['existing_trial_action'] = action
                        found.append(action['id'])
                if found:
                    group['existing_trial_action_ids'] = sorted(found)
                out.write(scanner.encoded(group)+'\n')
        temporary.replace(path)


def write_cross_links(stage):
    """Shared keys link independent groups and carry no error priority."""
    left = stage/'traditional/review.sqlite3'
    right = stage/'simplified/review.sqlite3'
    counts = Counter()
    with closing(sqlite3.connect(left.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('PRAGMA temp_store=MEMORY')
        db.execute('ATTACH DATABASE ? AS other',(right.as_uri()+'?mode=ro',))
        db.execute('PRAGMA query_only=ON')
        query = '''SELECT a.comparison_key,a.detail,b.detail FROM groups a
                   JOIN other.groups b ON a.comparison_key=b.comparison_key ORDER BY a.comparison_key'''
        with (stage/'cross-baseline-links.jsonl').open('w',encoding='utf-8',newline='\n') as stream:
            for key,one,two in db.execute(query):
                a,b = json.loads(one),json.loads(two)
                ar,br = set(a['readings_by_source'].get('luna',[])),set(b['readings_by_source'].get('ice',[]))
                relation = 'equal' if ar==br else 'overlap' if ar & br else 'disjoint'
                counts[relation] += 1
                stream.write(scanner.encoded({'comparison_key':key,'traditional_group_id':a['group_id'],
                    'simplified_group_id':b['group_id'],'traditional_forms':a['forms'],'simplified_forms':b['forms'],
                    'traditional_readings':sorted(ar),'simplified_readings':sorted(br),'reading_relation':relation,
                    'purpose':'comparison_only','lexical_equivalence':'unreviewed','edit_authorized':False})+'\n')
    return dict(counts)


def scan_separate(stage, inputs, records_by_package, converters, base_rules, changes=(), deferred=()):
    if any(i['source'] not in BASELINES.values() for i in inputs):
        raise ValueError('Only Luna and Ice are supported baseline inputs')
    if {i['source'] for i in inputs} != set(BASELINES.values()):
        raise ValueError('Both independent baselines are required')
    summaries = {}
    for baseline,source in BASELINES.items():
        folder = stage/baseline
        folder.mkdir()
        selected = [i for i in inputs if i['source']==source]
        scoped_inputs = [{**i,'baseline':baseline} for i in selected]
        rules = copy.deepcopy(base_rules)
        rules.update(rule_version='quality-baselines-v1',review_namespace=baseline)
        rules['flags'] = {k:v for k,v in rules['flags'].items() if k not in CROSS_FLAGS}
        def checked_records(item):
            for record in records_by_package(item):
                if record['source']!=source or record['package']!=item['package']:
                    raise ValueError('Record belongs to a different baseline/package')
                yield record
        stats = scanner.scan(folder,scoped_inputs,checked_records,converters,rules)
        if CROSS_FLAGS.intersection(stats['groups_by_flag']):
            raise ValueError('Cross-baseline differences entered a baseline queue')
        known = {}
        for values,state in [(changes,'active_in_trial'),(deferred,'deferred_not_applied')]:
            for change in values:
                if change['baseline']==baseline:
                    known[change['record_id']] = {'id':change['id'],'operation':change['operation'],
                        'state':state,'scope':change['scope'],'new_code':change.get('new_code')}
        annotate_queues(folder,known)
        save(folder/'known-trial-actions.json',known)
        save(folder/'used-rules.json',rules)
        save(folder/'summary.json',{'baseline':baseline,'source':source,'input_view':'raw_source',
                                   'inputs':scoped_inputs,'statistics':stats})
        lines = ['# '+('朙月繁体' if source=='luna' else '雾凇简体')+'基线审核队列（本地）','',
                 '按固定原始输入重新计算，只包含本基线记录。跨基线读音差异不进入本队列优先级。',
                 '全部组仍为pending；单字、字形变体和未标记项均不代表已获核心库准入。','',
                 '| 队列 | 组数 |','| --- | ---: |']
        for priority in scanner.PRIORITIES:
            lines.append(f"| {priority} | {stats['groups_by_priority'].get(priority,0):,} |")
        lines += ['', 'review.sqlite3保留全部原始记录与组；P0/P1/P2的完整待审记录在对应JSONL。review-start.jsonl提供规则覆盖与未标记分层样本。',
                  '同一比较键在两条基线有不同group_id，legacy_comparison_group_id可追溯旧混合扫描的组；这些ID都不是最终词条ID。',
                  '现有试验修正另列known-trial-actions.json；相关队列行带existing_trial_action，原始代码和扫描状态未被修改。',
                  '原始队列会继续显示已在试验版处理的记录，不应重复套用修正；活动和暂缓状态以本次used-overrides.json为准。',
                  '报告、数据库、样本及统计仅本地保存，不提交GitHub。','']
        (folder/'README.md').write_text('\n'.join(lines),encoding='utf-8')
        summaries[baseline] = stats
    cross = write_cross_links(stage)
    count = sum(cross.values())
    return {'baselines':summaries,'cross_baseline_reading_relations':cross,'shared_comparison_keys':count,
            'unique_comparison_keys_across_baselines':sum(s['comparison_groups'] for s in summaries.values())-count,
            'records':sum(s['records'] for s in summaries.values()),'input_view':'raw_source',
            'policy':'All groups pending. Shared keys do not prove lexical equivalence or authorize replacement.'}


def run(cache, destination, overrides):
    import opencc
    destination = scanner.output_path(ROOT,destination)
    config = trial.read_json(overrides)
    trial.validate_baselines(config)
    inputs, originals = scanner.load_inputs(ROOT,cache)
    expected = {x['package']:x for x in config['inputs']}
    if set(expected)!={x['package'] for x in inputs}:
        raise ValueError('Override and scan input scopes differ')
    for item in inputs:
        for name in ('dictionary','sha256','provenance_sha256','manifest_sha256'):
            if item.get(name)!=expected[item['package']].get(name):
                raise ValueError('Override input no longer matches scan: '+item['package'])
    rules = trial.read_json(ROOT/'quality/rules-v1.json')
    if version('OpenCC')!=rules['opencc_version']:
        raise ValueError('OpenCC version differs from pinned rules')
    converters = tuple(opencc.OpenCC(c) for c in ('t2s','s2t','s2tw','s2hk'))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.baseline-scan-',dir=destination.parent) as temporary:
        stage = Path(temporary)/'result'
        stage.mkdir()
        stats = scan_separate(stage,inputs,lambda item:scanner.source_rows(ROOT,item,originals,converters[0]),
                              converters,rules,config['changes'],config.get('deferred_changes',[]))
        if stats['records']!=830433 or stats['unique_comparison_keys_across_baselines']!=804658:
            raise ValueError('Unexpected pinned input coverage')
        for item in inputs:
            scanner.check_hash(ROOT/item['dictionary'],item['sha256'])
        (stage/'used-overrides.json').write_bytes(overrides.read_bytes())
        (stage/'used-scanner.py').write_bytes(Path(__file__).read_bytes())
        (stage/'used-quality-engine.py').write_bytes((ROOT/'tools/scan_quality.py').read_bytes())
        save(stage/'summary.json',stats)
        lines = ['# 简繁双基线审核队列（本地）','',
                 '朙月作为繁体基线，雾凇作为简体基线。各自计算审核优先级，互不取代。',
                 '本轮扫描固定原始输入；本地试验修正只作为旁注，不改原文或直接审批核心词。','',
                 '| 基线 | 记录数 | 比较组数 | P0 | P1 | P2 | 未标记 |',
                 '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for baseline,s in stats['baselines'].items():
            lines.append('| '+('朙月繁体' if baseline=='traditional' else '雾凇简体')+' | '+
                         ' | '.join(f'{v:,}' for v in [s['records'],s['comparison_groups']]+[s['groups_by_priority'].get(p,0) for p in scanner.PRIORITIES])+' |')
        lines += ['',f"两条线共有{stats['shared_comparison_keys']:,}个比较键，跨线去重后的比较键数为{stats['unique_comparison_keys_across_baselines']:,}；这不是独立词义数或已通过审核的词数。",'',
                  '[繁体队列](traditional/README.md) · [简体队列](simplified/README.md)',
                  '跨线对照在cross-baseline-links.jsonl，仅列字形、读音集合与组ID，不设置错误优先级，不授权覆盖。',
                  '同一比较键可能包含不同词义，任何后续关联或改码仍须按本基线复核。',
                  '本目录全部材料仅本地保存，禁止提交、推送或上传GitHub。','']
        (stage/'README.md').write_text('\n'.join(lines),encoding='utf-8')
        save(stage/'output-hashes.json',{p.relative_to(stage).as_posix():scanner.digest(p) for p in sorted(stage.rglob('*')) if p.is_file()})
        if destination.exists():raise ValueError('Output appeared during scan; refusing overwrite')
        stage.rename(destination)
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=ROOT/'.cache/candidates')
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--overrides',type=Path,default=ROOT/'quality/wahoo-overrides-v2.json')
    args=parser.parse_args()
    run(args.cache,args.output_dir,args.overrides)
