"""用户指定箭头符号的精确准入校验；历史文件以可逆追加方式保留。"""
import csv
import gzip
import hashlib
import io
import json
import traditional_user_removal
import simplified_compaction

METADATA = 'metadata/arrow-admission-20261220.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(package, name):
    data = (package / name).read_bytes()
    data = gzip.decompress(data) if name.endswith('.gz') else data
    return traditional_user_removal.restore_parent(package, name, simplified_compaction.restore_parent(package, name, data))


def restore_parent(package, name, data):
    """仅撤销此次追加；更早的历史快照交由原有来源锁验证。"""
    data = traditional_user_removal.restore_parent(package, name, simplified_compaction.restore_parent(package, name, data))
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    prefix = data[:spec['before_bytes']]
    if sha(prefix) != spec['before_sha256'] or data[len(prefix):] != spec['suffix'].encode('utf-8'):
        raise ValueError('箭头追加无法还原原文件：' + name)
    return prefix


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    baseline = revision['baseline']
    if baseline not in ('simplified', 'traditional'):
        raise ValueError('箭头准入基线无效')
    dictionary = 'wahoo_main.dict.yaml' if baseline == 'simplified' else 'wahoo_main_traditional.dict.yaml'
    essay = 'wahoo_' + baseline + '_essay.txt'
    provenance = 'provenance.tsv.gz' if baseline == 'simplified' else 'provenance.tsv'
    required = {dictionary, essay, provenance}
    if baseline == 'traditional':
        required.add('essay.provenance.tsv')
    if set(revision['files']) != required:
        raise ValueError('箭头准入文件范围不完整')
    entries = revision['entries']
    if [r['text'] for r in entries] != ['→', '←'] or any(r['code'] != 'jian tou' for r in entries):
        raise ValueError('箭头词形或拼音超出授权范围')
    if any(type(r['frequency']) is not int or r['frequency'] <= 0 for r in entries):
        raise ValueError('箭头编辑词频无效')
    current, parent = {}, {}
    for name, spec in revision['files'].items():
        data = read_bytes(package, name)
        if len(data) != spec['after_bytes'] or sha(data) != spec['after_sha256']:
            raise ValueError('箭头准入当前文件不匹配：' + name)
        current[name] = data
        parent[name] = restore_parent(package, name, data)
        if parent[name] == data:
            raise ValueError('箭头追加记录为空：' + name)
    expected = {
        dictionary: ''.join(r['text']+'\t'+r['code']+'\n' for r in entries),
        essay: ''.join(r['text']+'\t'+str(r['frequency'])+'\n' for r in entries),
    }
    for name, suffix in expected.items():
        if current[name] != parent[name] + suffix.encode('utf-8'):
            raise ValueError('箭头准入超出精确追加范围：' + name)
    old_words = {r.split('\t')[0] for r in parent[dictionary].decode('utf-8').split('\n...\n', 1)[1].splitlines()}
    old_frequency = {r.split('\t')[0] for r in parent[essay].decode('utf-8').splitlines()}
    if {'→', '←'} & (old_words | old_frequency):
        raise ValueError('箭头词条或词频重复收录')
    for name in required - {dictionary, essay}:
        header = parent[name].split(b'\n', 1)[0] + b'\n'
        suffix = current[name][len(parent[name]):]
        rows = list(csv.DictReader(io.StringIO((header + suffix).decode('utf-8')), delimiter='\t'))
        if rows != [entry['provenance'][name] for entry in entries]:
            raise ValueError('箭头逐条来源与追加内容不一致')
        for row, entry in zip(rows, entries):
            text_key = 'text' if baseline == 'simplified' else 'output_text'
            if row[text_key] != entry['text']:
                raise ValueError('箭头来源词形不一致')
            if name != 'essay.provenance.tsv':
                weight_key = 'weight' if baseline == 'simplified' else 'selected_weight'
                if row['code'] != entry['code'] or row[weight_key] or int(row['output_line']) != entry['dictionary_line']:
                    raise ValueError('箭头来源编码、空权重或行号不一致')
            elif int(row['selected_weight']) != entry['frequency']:
                raise ValueError('箭头词频来源不一致')
    for i, entry in enumerate(entries, 1):
        if entry['dictionary_line'] != len(parent[dictionary].splitlines()) + i or entry['essay_line'] != len(parent[essay].splitlines()) + i:
            raise ValueError('箭头追加行号不连续')
    return {'baseline': baseline, 'added_records': len(entries)}
