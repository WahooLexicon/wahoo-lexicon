"""核验8105单字并入简体主库的逐条来源，并精确重建合并前文件。"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import simplified_format
from pathlib import Path

MIGRATION = 'metadata/character-integration-20261219'
DICTIONARY = 'wahoo_main.dict.yaml'
ESSAY = 'wahoo_simplified_essay.txt'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(package, name):
    data = (package / name).read_bytes()
    return gzip.decompress(data) if name.endswith('.gz') else data


def source_lock(package):
    return json.loads((package / MIGRATION / 'source.lock.json').read_text(encoding='utf-8'))


def records(package):
    with gzip.open(package / MIGRATION / 'records.jsonl.gz', 'rt', encoding='utf-8') as stream:
        return [json.loads(line) for line in stream]


def restore_parent(package, name, data=None):
    """只撤销单字合并；先前词频迁移记录保持原样。压缩文件参数指解压字节。"""
    if data is None:
        data = read_bytes(package, name)
    data = simplified_format.restore_parent(package, name, data)
    if not (package / MIGRATION / 'source.lock.json').exists():
        return data
    lock = source_lock(package)
    spec = lock['files'].get(name)
    if spec is None or sha(data) == spec['before_sha256']:
        return data
    if sha(data) != spec['after_sha256']:
        raise ValueError('单字合并后文件与来源锁不一致：' + name)
    if name == 'changes.json.gz':
        suffix = lock['changes_suffix'].encode('utf-8')
        if not data.endswith(suffix):
            raise ValueError('单字合并修改记录不一致')
        result = data[:-len(suffix)] + b'}\n'
    else:
        lines = data.decode('utf-8').splitlines(keepends=True)
        if len(lines) != spec['after_lines']:
            raise ValueError('单字合并文件行数不一致')
        lines = lines[:spec['before_lines']]
        for edit in spec['edits']:
            if lines[edit['line'] - 1] != edit['after']:
                raise ValueError('单字合并精确修改不一致')
            lines[edit['line'] - 1] = edit['before']
        result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('无法精确重建单字合并前文件：' + name)
    return result


def validate(package):
    import simplified_frequency as frequency
    simplified_format.validate(package)
    lock = source_lock(package)
    if sha((package / MIGRATION / 'records.jsonl.gz').read_bytes()) != lock['records_sha256']:
        raise ValueError('单字合并逐条记录哈希不一致')
    for name, spec in lock['files'].items():
        if sha(simplified_format.restore_parent(package, name, read_bytes(package, name))) != spec['after_sha256']:
            raise ValueError('单字合并输出哈希不一致：' + name)
    source = package.parent / 'wahoo_ice_8105'
    for name, digest in lock['source_files'].items():
        if sha((source / name).read_bytes()) != digest:
            raise ValueError('单字来源文件哈希不一致：' + name)
    source_lines = (source / 'wahoo_ice_8105.dict.yaml').read_text(encoding='utf-8').splitlines()
    source_provenance = list(csv.DictReader(io.StringIO((source / 'provenance.tsv').read_text(encoding='utf-8')), delimiter='\t'))
    entries = records(package)
    if len(entries) != len(source_provenance):
        raise ValueError('单字逐条记录未完整覆盖来源表')
    lines = simplified_format.restore_parent(package, DICTIONARY, read_bytes(package, DICTIONARY)).decode('utf-8').splitlines()
    parent_lines = restore_parent(package, DICTIONARY).decode('utf-8').splitlines()
    parent_body = '\n'.join(parent_lines).split('\n...\n', 1)[1].splitlines()
    before = {tuple(row.split('\t')[:2]): row for row in parent_body}
    old_frequency = dict(line.split('\t') for line in restore_parent(package, ESSAY).decode('utf-8').splitlines())
    base = {t: int(w) for t, w in old_frequency.items()}
    for row in source_provenance:
        if row['weight'] != '':
            base[row['text']] = max(base.get(row['text'], 0), int(row['weight']))
    actual_frequency = {t: int(w) for t, w in (line.split("\t") for line in
        simplified_format.restore_header(package, ESSAY, read_bytes(package, ESSAY)).decode("utf-8").splitlines())}
    if actual_frequency != base or list(actual_frequency) != list(base):
        raise ValueError('合并后的基础词频不是本体系同字原权重最大值')
    expected_lines = list(parent_lines)
    missing = []
    for entry, original in zip(entries, source_provenance):
        if entry['source'] != original:
            raise ValueError('逐条记录没有保留完整单字来源')
        t, c, w = (original[k] for k in ('text', 'code', 'weight'))
        source_raw = source_lines[int(original['output_line']) - 1]
        if entry['source_raw'] != source_raw or source_raw.split('\t') != ([t, c, w] if w else [t, c]):
            raise ValueError('原字音记录不一致')
        expected = '' if w == '' else frequency.percentage(int(w), base[t])
        if entry['base'] != base.get(t) or entry['new_weight'] != expected:
            raise ValueError('单字基础值或读音百分比没有保留原权重：' + t)
        raw = '\t'.join((t, c, expected))
        key = (t, c)
        if key in before:
            if entry['operation'] != 'merge_duplicate' or entry['parent_raw'] != before[key]:
                raise ValueError('同字同音合并记录不一致')
            if parent_lines[entry['output_line'] - 1] != entry['parent_raw']:
                raise ValueError('重叠记录原行号不一致')
            expected_lines[entry['output_line'] - 1] = raw
        else:
            if entry['operation'] != 'append' or entry['output_line'] != len(expected_lines) + 1:
                raise ValueError('追加单字的顺序或行号不一致')
            expected_lines.append(raw)
        if w == '':
            missing.append({'text': t, 'code': c, 'reason': '原来源权重为空，保留未赋值'})
    if lines != expected_lines or missing != lock['unassigned']:
        raise ValueError('主库没有精确保留合并前记录及全部单字记录')
    body = '\n'.join(lines).split('\n...\n', 1)[1].splitlines()
    readings = [row.split('\t') for row in body]
    if len({tuple(r[:2]) for r in readings}) != len(readings):
        raise ValueError('合并后仍有重复字音记录')
    if set(r[0] for r in readings) - set(base) != {r['text'] for r in missing}:
        raise ValueError('存在未声明的词频缺失')
    if any(any(c.isdecimal() for c in r[0]) or r[2] and (not r[2].endswith('%') or r[2] == '100%') for r in readings):
        raise ValueError('主库包含数字文本、固定权重或无须填写的100%')
    provenance = list(csv.DictReader(io.StringIO(simplified_format.restore_header(package, 'provenance.tsv.gz', read_bytes(package, 'provenance.tsv.gz')).decode('utf-8')), delimiter='\t'))
    if len(provenance) != len(readings) or len({r['output_line'] for r in provenance}) != len(readings):
        raise ValueError('合并后的逐条来源没有唯一覆盖主库')
    for row in provenance:
        if lines[int(row['output_line']) - 1] != '\t'.join(row[k] for k in ('text', 'code', 'weight')):
            raise ValueError('来源记录与主库字段不一致')
    by_line = {int(row['output_line']): row for row in provenance}
    for entry in entries:
        row, original = by_line[entry['output_line']], entry['source']
        if lock['id'] not in row['change_id'].split(';'):
            raise ValueError('来源记录缺少单字合并标识')
        if entry['operation'] == 'append':
            for field in ('source_commit', 'source_path', 'source_line'):
                if row[field] != original[field]:
                    raise ValueError('追加单字的原始来源不一致')
    for name in ('provenance.tsv.gz', 'changes.json.gz'):
        restore_parent(package, name)
    return {'records': len(readings), 'words': len(base),
            'percentage_records': sum(bool(r[2]) for r in readings),
            'unassigned_words': len(missing)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    print(json.dumps(validate(Path(__file__).resolve().parents[1] / 'candidates/wahoo_main'), ensure_ascii=False))
