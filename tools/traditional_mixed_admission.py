"""繁体英文／混合词补充的精确来源核验及历史文件还原。"""
import csv
import hashlib
import io
import json
import re
import symbol_admission

METADATA = 'metadata/mixed-admission-from-simplified-20261220'
DICTIONARY = 'wahoo_main_traditional.dict.yaml'
ESSAY = 'wahoo_traditional_essay.txt'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(package, name):
    return symbol_admission.restore_parent(package, name, (package / name).read_bytes())


def source_lock(package):
    return json.loads((package / METADATA / 'source.lock.json').read_text(encoding='utf-8'))


def records(package):
    return json.loads((package / METADATA / 'records.json').read_text(encoding='utf-8'))


def restore_parent(package, name, data):
    data = symbol_admission.restore_parent(package, name, data)
    if not (package / METADATA / 'source.lock.json').exists():
        return data
    spec = source_lock(package)['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    prefix, suffix = data[:spec['before_bytes']], data[spec['before_bytes']:]
    if sha(prefix) != spec['before_sha256'] or sha(suffix) != spec['suffix_sha256']:
        raise ValueError('繁体混合词补充无法精确还原：' + name)
    return prefix


def validate(package):
    lock = source_lock(package)
    if sha((package / METADATA / 'records.json').read_bytes()) != lock['records_sha256']:
        raise ValueError('繁体混合词逐条记录哈希不一致')
    parent = {}
    for name, spec in lock['files'].items():
        data = read_bytes(package, name)
        if sha(data) != spec['after_sha256'] or len(data) != spec['after_bytes']:
            raise ValueError('繁体混合词输出文件与来源锁不一致：' + name)
        parent[name] = restore_parent(package, name, data)
    if sha((package / lock['previous_routing_metadata']).read_bytes()) != lock['previous_routing_sha256']:
        raise ValueError('历史分流清单被改写')
    rows = records(package)
    if len(rows) != 279 or len({r['converted_text'] for r in rows}) != 279:
        raise ValueError('本批应恰好覆盖原简体279个不同词形')
    old = parent[DICTIONARY].decode('utf-8').splitlines()
    old_words = {r.split('\t')[0] for r in old[old.index('...')+1:]}
    lines = read_bytes(package, DICTIONARY).decode('utf-8').splitlines()
    old_frequency = dict(r.split('\t') for r in parent[ESSAY].decode('utf-8').splitlines())
    essay_lines = read_bytes(package, ESSAY).decode('utf-8').splitlines()
    frequency = dict(r.split('\t') for r in essay_lines)
    if len(frequency) != len(essay_lines):
        raise ValueError('繁体词频存在重复文本')
    added = []
    for row in rows:
        text, value = row['converted_text'], row['frequency']['value']
        raw = row['output_record']
        if raw != lines[row['output_line']-1] or raw.split('\t')[0] != text or len(raw.split('\t')) != 2:
            raise ValueError('词形、编码或空权重与准入记录不一致')
        if frequency.get(text) != str(value):
            raise ValueError('繁体词频没有匹配指定简体来源值：' + text)
        if row['frequency']['source_essay_record'] != row['source_record'].split('\t')[0] + '\t' + str(value):
            raise ValueError('词频来源原记录不一致')
        if row['operation'] == 'append':
            if text in old_words or text in old_frequency or raw != text + '\t' + row['converted_code']:
                raise ValueError('重复新增或编码不一致')
            if row['output_line'] != len(old) + len(added) + 1 or row['frequency']['previous_traditional_value'] is not None:
                raise ValueError('追加行号或原词频状态不正确')
            added.append(row)
        elif row['operation'] == 'keep_existing':
            if (old[row['output_line']-1] != raw or old_frequency[text] != str(value)
                    or row['frequency']['previous_traditional_value'] != value):
                raise ValueError('已有记录被覆盖')
        else:
            raise ValueError('未知准入操作')
    if len(added) != 143:
        raise ValueError('本批应追加143词')
    if parent[DICTIONARY] + ''.join(r['output_record']+'\n' for r in added).encode('utf-8') != read_bytes(package, DICTIONARY):
        raise ValueError('主库发生准入范围外的修改')
    if parent[ESSAY] + ''.join(r['converted_text']+'\t'+str(r['frequency']['value'])+'\n' for r in added).encode('utf-8') != read_bytes(package, ESSAY):
        raise ValueError('词频发生准入范围外的修改')
    for name in ['provenance.tsv', 'essay.provenance.tsv']:
        data = read_bytes(package, name)
        header = parent[name].split(b'\n',1)[0] + b'\n'
        subset = list(csv.DictReader(io.StringIO((header+data[len(parent[name]):]).decode('utf-8')),delimiter='\t'))
        if len(subset) != len(added):
            raise ValueError('新增来源行数不正确')
        for row, entry in zip(subset, added):
            if row['source_lines'] != entry['id'] or row['output_text'] != entry['converted_text'] or row['selected_source_text'] != entry['source_record'].split('\t')[0]:
                raise ValueError('新增来源没有逐词对应')
            if name == 'provenance.tsv':
                if row['selected_weight'] or row['code'] != entry['converted_code'] or int(row['output_line']) != entry['output_line']:
                    raise ValueError('主库来源的编码、权重或行号不一致')
            elif int(row['selected_weight']) != entry['frequency']['value']:
                raise ValueError('词频来源值不一致')
    body = [r.split('\t') for r in lines[lines.index('...')+1:]]
    if len({tuple(r[:2]) for r in body}) != len(body):
        raise ValueError('主库有重复词音记录')
    if any(any(c.isdecimal() for c in r[0]) for r in body) or any(any(c.isdecimal() for c in w) for w in frequency):
        raise ValueError('发现禁止收录的含数字词条')
    if any(len(r) not in (2,3) or len(r)==3 and not r[2].endswith('%') for r in body):
        raise ValueError('主库含无效权重字段')
    return {'source_records':len(rows),'added':len(added),'dictionary_records':len(body),'mixed_records':sum(bool(re.search('[A-Za-z]',r[0])) for r in body),'essay_records':len(frequency)}
