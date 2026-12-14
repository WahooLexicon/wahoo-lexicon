#!/usr/bin/env python3
"""Read-only quality scan of Luna and all three Ice candidate batches.

All generated data, review queues and samples stay under ignored reports/.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
from decimal import Decimal
import hashlib
import heapq
from importlib.metadata import version
from itertools import combinations, groupby, zip_longest
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata

from analyze_candidates import digest, han_only, normalize_code, rows
from build_ice_common import key

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('wahoo_ice_common', 'wahoo_ice_frost_extra', 'wahoo_ice_clover_extra')
PRIORITIES = ('P0', 'P1', 'P2', 'NONE')
WEIGHT = re.compile(r'\d+(?:\.\d+)?%?\Z')


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def check_hash(path, expected):
    if not path.is_file() or digest(path) != expected:
        raise ValueError('Missing or altered pinned input: '+str(path))


def output_path(root, destination):
    reports = (root/'reports').resolve()
    destination = destination.resolve()
    if destination == reports or not destination.is_relative_to(reports):
        raise ValueError('Quality scan output must be a subdirectory of local reports/')
    if destination.exists():
        raise ValueError('Output already exists; choose a new report directory to preserve review work')
    return destination


def load_inputs(root, cache):
    baseline = next(x for x in json.loads((root/'sources.lock.json').read_text('utf-8'))['sources'] if x['id']=='luna-pinyin')
    check_hash(root/baseline['file'], baseline['sha256'])
    inputs = [{'package':'luna', 'source':'luna', 'dictionary':baseline['file'], 'sha256':baseline['sha256'], 'upstream':[baseline]}]
    upstream_lines = {}
    fixed_ice = {}
    for package in PACKAGES:
        directory = root/'candidates'/package
        manifest = json.loads((directory/'manifest.json').read_text('utf-8'))
        if manifest['dictionary_data_sources'] != ['iDvel/rime-ice']:
            raise ValueError('Unexpected candidate data source: '+package)
        for name, meta in manifest['artifacts'].items():
            check_hash(directory/name, meta['sha256'])
        upstream = [x for x in manifest['inputs'] if x['source']=='ice']
        for item in upstream:
            identity = (item['commit'], item['sha256'])
            if item['path'] in fixed_ice and fixed_ice[item['path']] != identity:
                raise ValueError('Ice versions differ between batches')
            fixed_ice[item['path']] = identity
            if item['path'] not in upstream_lines:
                original = cache/item['cache_path']
                check_hash(original, item['sha256'])
                upstream_lines[item['path']] = original.read_text('utf-8-sig').splitlines()
        relative = directory.relative_to(root).as_posix()
        inputs.append({'package':package, 'source':'ice', 'dictionary':relative+'/'+package+'.dict.yaml',
                       'sha256':digest(directory/(package+'.dict.yaml')),
                       'provenance':relative+'/'+package+'.provenance.tsv',
                       'provenance_sha256':digest(directory/(package+'.provenance.tsv')),
                       'manifest_sha256':digest(directory/'manifest.json'), 'upstream':upstream})
    return inputs, upstream_lines


def source_rows(root, item, originals, converter):
    if item['source']=='luna':
        for line, text, code, weight in rows(root/item['dictionary']):
            yield {'package':'luna','source':'luna','input_line':line,'upstream_path':item['dictionary'],
                   'upstream_line':line,'text':text,'code':code,'weight':weight,'comparison_scope':''}
        return
    with (root/item['provenance']).open(encoding='utf-8') as stream:
        provenance = csv.DictReader(stream, delimiter='\t')
        for number, pair in enumerate(zip_longest(rows(root/item['dictionary']), provenance), 1):
            data, origin = pair
            if data is None or origin is None:
                raise ValueError('Dictionary/provenance lengths differ: '+item['package'])
            line, text, code, weight = data
            if origin['record'] != str(number) or (text,code,weight) != tuple(origin[x] for x in ('text','code','weight')):
                raise ValueError('Dictionary/provenance values differ: '+item['package']+':'+str(line))
            if origin['comparison_key'] != key(text,converter):
                raise ValueError('Provenance comparison key mismatch')
            upstream_line = int(origin['source_line'])
            original = originals[origin['source_path']]
            if not 1 <= upstream_line <= len(original):
                raise ValueError('Invalid upstream line')
            # Ice inputs in these pinned packages have three literal fields.
            if original[upstream_line-1] != '\t'.join((text,code,weight)):
                raise ValueError('Ice original fields differ at '+origin['source_path']+':'+str(upstream_line))
            yield {'package':item['package'],'source':'ice','input_line':line,'upstream_path':origin['source_path'],
                   'upstream_line':upstream_line,'text':text,'code':code,'weight':weight,
                   'comparison_scope':origin.get('comparison_scope','')}


def record_signals(record, rules):
    text, code, weight = (record[x] for x in ('text','code','weight'))
    flags = set()
    try:
        normalized = normalize_code(code)
    except ValueError:
        normalized = None
        flags.add('invalid_code_format')
    if not weight:
        if record['source'] not in rules.get('allowed_missing_weight_sources',[]):
            flags.add('missing_weight')
        bucket = 'missing'
    elif not WEIGHT.fullmatch(weight):
        flags.add('invalid_weight_format')
        bucket = 'invalid'
    elif weight.endswith('%'):
        bucket = 'percentage'
    else:
        bucket = 'numeric_low' if Decimal(weight) <= Decimal(rules['low_numeric_weight_max']) else 'numeric_other'
    if '\ufffd' in text or any(unicodedata.category(c) in {'Cc','Cf','Cs'} for c in text):
        flags.add('suspicious_unicode')
    if text != unicodedata.normalize('NFC',text):
        flags.add('nfc_changed')
    if not han_only(text):
        flags.add('non_han_text')
    elif normalized and len(text) != len(normalized.split()):
        flags.add('syllable_count_mismatch')
    if len(text) > rules['long_text_threshold']:
        flags.add('long_text')
    return normalized, sorted(flags), bucket


def classify_group(comparison_key, records, converters, rules):
    simplify, traditional, taiwan, hongkong = converters
    flags = {flag for r in records for flag in json.loads(r['row_flags'])}
    forms = sorted({r['text'] for r in records})
    by_source, by_form = defaultdict(set), defaultdict(set)
    for r in records:
        if r['normalized_code'] is not None:
            by_source[r['source']].add(r['normalized_code'])
            by_form[r['text']].add(r['normalized_code'])
    readings = sorted(set().union(*by_source.values()))
    if len(forms) > 1:
        flags.add('form_collision')
    if len(readings) > 1:
        flags.add('multiple_readings')
    if len({(r['text'],r['code']) for r in records}) < len(records):
        flags.add('duplicate_text_code')
    if 'luna' in by_source and 'ice' in by_source and by_source['luna'] != by_source['ice']:
        flags.add('source_readings_differ' if by_source['luna'] & by_source['ice'] else 'source_readings_disjoint')
    if any(not a & b for a,b in combinations(by_form.values(),2)):
        flags.add('form_readings_disjoint')
    generic = traditional.convert(comparison_key)
    back = simplify.convert(generic)
    tw, hk = taiwan.convert(comparison_key), hongkong.convert(comparison_key)
    if back != comparison_key:
        flags.add('roundtrip_changed')
    if len({generic,tw,hk}) > 1:
        flags.add('regional_forms_differ')
    if any(unicodedata.normalize('NFC',form) != comparison_key and unicodedata.normalize('NFC',form) != generic for form in forms):
        flags.add('original_form_not_reproduced')
    flags = sorted(flags)
    priority = min((rules['flags'][f]['priority'] for f in flags), default='NONE')
    legacy_id = 'qg_'+hashlib.sha256((rules['comparison_rule']+'\0'+comparison_key).encode()).hexdigest()
    namespace = rules.get('review_namespace', '')
    group_id = ('qg_'+hashlib.sha256((namespace+'\0'+rules['comparison_rule']+'\0'+comparison_key).encode()).hexdigest()
                if namespace else legacy_id)
    scoped = {'baseline':namespace, 'legacy_comparison_group_id':legacy_id} if namespace else {}
    return {**scoped, 'group_id':group_id, 'comparison_key':comparison_key, 'decision':'pending', 'priority':priority,
            'unit_scope':'character' if len(comparison_key)==1 else 'lexical_candidate',
            'flags':flags,'forms':forms,'readings_by_source':{s:sorted(v) for s,v in sorted(by_source.items())},
            'packages':sorted({r['package'] for r in records}), 'record_count':len(records),
            'machine_form_references':{'s2t':generic,'t2s_after_s2t':back,'s2tw':tw,'s2hk':hk}}


class Sampler:
    """Keep deterministic bottom-hash samples, never a frequency/quality verdict."""
    def __init__(self, limit, seed):
        self.limit, self.seed, self.heaps = limit, seed, {}

    def add(self, stratum, group_id):
        rank = int.from_bytes(hashlib.sha256((self.seed+'\0'+stratum+'\0'+group_id).encode()).digest(),'big')
        heap = self.heaps.setdefault(stratum,[])
        item = (-rank,group_id)
        if len(heap) < self.limit:
            heapq.heappush(heap,item)
        elif item > heap[0]:
            heapq.heapreplace(heap,item)

    def selections(self):
        result = defaultdict(list)
        for stratum, heap in sorted(self.heaps.items()):
            for _, group_id in sorted(heap,reverse=True):
                result[group_id].append(stratum)
        return result


def create_database(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript('''
        PRAGMA foreign_keys=ON;
        PRAGMA temp_store=MEMORY;
        CREATE TABLE inputs(package TEXT PRIMARY KEY, metadata TEXT NOT NULL);
        CREATE TABLE records(record_id TEXT PRIMARY KEY, package TEXT NOT NULL REFERENCES inputs(package),
          source TEXT NOT NULL, input_line INTEGER NOT NULL, upstream_path TEXT NOT NULL,
          upstream_line INTEGER NOT NULL, text TEXT NOT NULL, code TEXT NOT NULL, weight TEXT NOT NULL,
          comparison_scope TEXT NOT NULL, comparison_key TEXT NOT NULL, normalized_code TEXT,
          row_flags TEXT NOT NULL, weight_bucket TEXT NOT NULL);
        CREATE TABLE groups(group_id TEXT PRIMARY KEY, comparison_key TEXT NOT NULL UNIQUE,
          priority TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision='pending'), unit_scope TEXT NOT NULL,
          detail TEXT NOT NULL);
        CREATE TABLE flags(group_id TEXT NOT NULL REFERENCES groups(group_id), flag TEXT NOT NULL,
          priority TEXT NOT NULL, PRIMARY KEY(group_id,flag));
    ''')
    return db


def detailed_group(db, group):
    return {**group, 'records':[dict(r) for r in db.execute('SELECT * FROM records WHERE comparison_key=? ORDER BY package,input_line',(group['comparison_key'],))]}


def scan(stage, inputs, records_by_package, converters, rules):
    db = create_database(stage/'review.sqlite3')
    stats = {'records':0,'comparison_groups':0,'rows_by_package':{},'groups_by_priority':Counter(),
             'groups_by_unit_scope':Counter(),'groups_by_flag':Counter(),'row_flags':Counter(),
             'groups_by_package':Counter(),'rows_by_weight_bucket':Counter(),'rows_by_comparison_scope':Counter()}
    flagged = Sampler(rules['flag_sample_per_rule'], rules['sample_seed'])
    unflagged = Sampler(rules['unflagged_sample_per_stratum'],rules['sample_seed'])
    try:
        for item in inputs:
            db.execute('INSERT INTO inputs VALUES (?,?)',(item['package'],encoded(item)))
            count = 0
            for r in records_by_package(item):
                normalized, flags, bucket = record_signals(r,rules)
                normalized_text = key(r['text'],converters[0])
                values = (r['package']+':'+str(r['input_line']),r['package'],r['source'],r['input_line'],r['upstream_path'],
                          r['upstream_line'],r['text'],r['code'],r['weight'],r['comparison_scope'],normalized_text,normalized,encoded(flags),bucket)
                db.execute('INSERT INTO records VALUES ('+','.join(['?']*14)+')',values)
                count += 1
                stats['row_flags'].update(flags)
                stats['rows_by_weight_bucket'][r['source']+'/'+bucket] += 1
                if r['comparison_scope']:
                    stats['rows_by_comparison_scope'][r['comparison_scope']] += 1
            stats['rows_by_package'][item['package']] = count
            stats['records'] += count
            db.commit()
            print(f"Scanned {item['package']}: {count:,} records",flush=True)
        db.execute('CREATE INDEX records_by_key ON records(comparison_key,package,input_line)')
        # Batches must remain disjoint by normalized key. Luna overlaps are intentional.
        overlap = db.execute("SELECT comparison_key FROM records WHERE source='ice' GROUP BY comparison_key HAVING COUNT(DISTINCT package)>1 LIMIT 1").fetchone()
        if overlap:
            raise ValueError('Ice candidate batches overlap by comparison key: '+overlap[0])
        db.commit()
        with ExitStack() as stack:
            queues = {p:stack.enter_context((stage/(p.lower()+'-queue.jsonl')).open('w',encoding='utf-8',newline='\n')) for p in PRIORITIES[:-1]}
            cursor = db.execute('SELECT * FROM records ORDER BY comparison_key,package,input_line')
            for text, row_group in groupby(cursor, key=lambda r:r['comparison_key']):
                records = [dict(r) for r in row_group]
                group = classify_group(text,records,converters,rules)
                db.execute('INSERT INTO groups VALUES (?,?,?,?,?,?)',(group['group_id'],text,group['priority'],'pending',group['unit_scope'],encoded(group)))
                for flag in group['flags']:
                    db.execute('INSERT INTO flags VALUES (?,?,?)',(group['group_id'],flag,rules['flags'][flag]['priority']))
                    flagged.add(flag,group['group_id'])
                if group['flags']:
                    queues[group['priority']].write(encoded({**group,'records':records})+'\n')
                else:
                    length = '1' if len(text)==1 else '2-4' if len(text)<=4 else '5-8' if len(text)<=8 else '9+'
                    for package,bucket in sorted({(r['package'],r['weight_bucket']) for r in records}):
                        unflagged.add(package+'|'+length+'|'+bucket,group['group_id'])
                stats['comparison_groups'] += 1
                stats['groups_by_priority'][group['priority']] += 1
                stats['groups_by_unit_scope'][group['unit_scope']] += 1
                stats['groups_by_flag'].update(group['flags'])
                stats['groups_by_package'].update(group['packages'])
                if stats['comparison_groups'] % 100000 == 0:
                    print(f"Grouped {stats['comparison_groups']:,} comparison keys",flush=True)
        db.commit()
        db.execute('CREATE INDEX flags_by_name ON flags(flag,group_id)')
        db.execute('CREATE INDEX groups_by_priority ON groups(priority,comparison_key)')
        selections = defaultdict(list)
        for label,sampler in [('flag',flagged),('unflagged_stratum',unflagged)]:
            for group_id,strata in sampler.selections().items():
                selections[group_id].extend(label+':'+s for s in strata)
        with (stage/'review-start.jsonl').open('w',encoding='utf-8',newline='\n') as stream:
            for group_id in sorted(selections):
                group = json.loads(db.execute('SELECT detail FROM groups WHERE group_id=?',(group_id,)).fetchone()[0])
                stream.write(encoded({**detailed_group(db,group),'sample_reasons':selections[group_id]})+'\n')
        stats['starter_review_groups'] = len(selections)
        stats['unflagged_sample_strata'] = len(unflagged.heaps)
        stats['decision_counts'] = {'pending':stats['comparison_groups'],'core':0,'extension':0,'reject':0}
        db.commit()
        if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok' or db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Review database integrity check failed')
    finally:
        db.close()
    return stats


def write_readme(stage, stats, rules):
    lines = ['# 万豪词库第一轮质量扫描（本地报告）','',
             '全部记录仍为待审。机器标记是复核线索，不是错误判定；未标记不代表审核通过。comparison_key和qg_标识是比较组，不是正式词语单元ID。','',
             f"扫描记录：{stats['records']:,}；比较键：{stats['comparison_groups']:,}。",'',
             '| 队列 | 比较组数 | 含义 |','| --- | ---: | --- |']
    descriptions = {'P0':'字段格式或字符异常，优先确认','P1':'读音或简繁关系需优先复核','P2':'字形、读音变体、重复或范围等一般复核','NONE':'未触发当前规则；仍待审'}
    for p in PRIORITIES:
        lines.append(f"| {p} | {stats['groups_by_priority'].get(p,0):,} | {descriptions[p]} |")
    lines += ['', '## 开始审核','',
              '先检查p0-queue.jsonl，再查看review-start.jsonl中的规则覆盖样本及未标记分层样本。完整P1/P2队列各保存在对应JSONL；review.sqlite3包含全部原始记录、比较组、标记和来源锁信息。每条队列记录带原始字段、批次、输入行号与上游文件行号。','',
              '样本按固定种子的哈希选取，每条规则最多'+str(rules['flag_sample_per_rule'])+'组，未标记组按批次、字长、权重类别各取最多'+str(rules['unflagged_sample_per_stratum'])+'组。样本去重后可对应多个入样原因，不是整体错误率估计。','',
              '审核决定应另建有依据的修正层；本扫描不改词条、权重、候选包或dist。单字单列为character；其余仅为lexical_candidate，不代表已判定适合基础库。','',
              '## 规则及数量','', '| 标记 | 优先级 | 比较组数 | 解释 |','| --- | --- | ---: | --- |']
    for flag,definition in rules['flags'].items():
        lines.append(f"| {flag} | {definition['priority']} | {stats['groups_by_flag'].get(flag,0):,} | {definition['reason']} |")
    lines += ['', '同一组可以有多个标记；表内数量不可相加作为问题词总量。', '', '## 适用边界','',
              '- 只检查拼音格式、音节数量和已导入来源间的读音差异，不证明真实读音正确；字母合法但音节拼写错误仍可能漏检。',
              '- 简繁转换和地区字形只是参考；不能穷尽一简多繁歧义，也未审核台湾或香港地区用词与读音。',
              '- 万象、白霜、四叶草只参与先前批次的成员筛选，本轮不导入其词条或读音，也不把同源词库的重合当成独立正确性证据。',
              '- 朙月原始空权重按已知来源格式保留并统计，不进入逐词缺权重队列；这不代表后续跨来源权重校准已经完成。',
              '- 不自动判定专业词、机械拼接或句子真实性；不进行词频归一化、常用度推断或输入效果验收。',
              '- 来源、哈希或逐条追溯不一致会终止扫描，不发布部分结果；不会把这些完整性错误仅降级为待审提示。',
              '- 本目录所有文件含分析或审核材料，仅保留本地，不提交或上传GitHub。','']
    (stage/'README.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')


def run(cache, destination):
    import opencc
    rules_path = ROOT/'quality/rules-v1.json'
    rules = json.loads(rules_path.read_text('utf-8'))
    if version('OpenCC') != rules['opencc_version']:
        raise ValueError('Install requirements-analysis.txt; OpenCC version must match rules')
    destination = output_path(ROOT,destination)
    inputs, originals = load_inputs(ROOT,cache)
    converters = tuple(opencc.OpenCC(c) for c in ('t2s','s2t','s2tw','s2hk'))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.quality-stage-',dir=destination.parent) as temp:
        stage = Path(temp)
        stats = scan(stage, inputs, lambda item:source_rows(ROOT,item,originals,converters[0]),converters,rules)
        if stats['records'] != 830433 or stats['comparison_groups'] != 804658:
            raise ValueError('Scope differs from pinned Luna + three batches; review expected input scope')
        write_readme(stage,stats,rules)
        (stage/'used-rules.json').write_bytes(rules_path.read_bytes())
        (stage/'used-scanner.py').write_bytes(Path(__file__).read_bytes())
        summary = {'rule_version':rules['rule_version'],'rules_sha256':digest(rules_path),
                   'scanner_sha256':digest(Path(__file__)),'parser_sha256':digest(ROOT/'tools/analyze_candidates.py'),
                   'comparison_helper_sha256':digest(ROOT/'tools/build_ice_common.py'),
                   'opencc_version':version('OpenCC'),'comparison_rule':rules['comparison_rule'],
                   'decision_policy':rules['decision_policy'],'inputs':inputs,'statistics':stats,
                   'output_sha256':{p.name:digest(p) for p in sorted(stage.iterdir())}}
        (stage/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
        # Both absolute paths are checked to stay under the local report root.
        reports = (ROOT/'reports').resolve()
        if not stage.resolve().is_relative_to(reports) or not destination.resolve().is_relative_to(reports):
            raise ValueError('Output path escaped report root')
        stage.rename(destination)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    print('Local review output: '+str(destination))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=ROOT/'.cache/candidates')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'reports/quality-scan-v1.1-2026-12-13')
    args = parser.parse_args()
    run(args.cache,args.output_dir)
