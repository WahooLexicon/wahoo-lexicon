"""简体独立词频的结构验证、精确迁移核验与历史重建。"""
import argparse
import csv
from decimal import Decimal, localcontext
import gzip
import hashlib
import io
import json
from pathlib import Path
import simplified_characters

MIGRATION = 'metadata/frequency-migration-20261219'
VOCABULARY = 'wahoo_simplified_essay'
ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def percentage(weight, base):
    if not 0 <= weight <= base or base <= 0:
        raise ValueError('迁移权重必须非负，基值必须为正，且权重不超过同词基础值')
    if weight == 0:
        return '0%'
    if weight == base:
        return ''
    with localcontext() as ctx:
        ctx.prec = 60
        value = (Decimal(weight) * 100 / Decimal(base)).quantize(Decimal('0.000000000000000001'))
    return format(value, 'f').rstrip('0').rstrip('.') + '%'


def source_lock(package):
    return json.loads((package / MIGRATION / 'source.lock.json').read_text(encoding='utf-8'))


def ledger(package):
    with gzip.open(package / MIGRATION / 'records.tsv.gz', 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream, delimiter='\t')


def read_frequency(path):
    result = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        fields = line.split('\t')
        if len(fields) != 2 or not fields[0] or not fields[1].isascii() or not fields[1].isdecimal():
            raise ValueError('简体词频格式无效')
        text, value = fields
        if text in result or any(c.isdecimal() for c in text):
            raise ValueError('简体词频重复或含数字词条：' + text)
        result[text] = int(value)
    return result


def restore_parent(package, name, data=None):
    """重建本轮前的精确字节；.gz 参数的数据和哈希均指解压内容。"""
    if data is None:
        data = (package / name).read_bytes()
        if name.endswith('.gz'):
            data = gzip.decompress(data)
    data = simplified_characters.restore_parent(package, name, data)
    lock = source_lock(package)
    spec = lock['files'].get(name)
    if spec is None:
        return data
    if sha(data) != spec['after_sha256']:
        raise ValueError('迁移后文件与来源锁不一致：' + name)
    if name == 'wahoo_main.dict.yaml':
        lines = data.decode('utf-8').split('\n...\n', 1)[1].splitlines()
        restored = []
        for i, row in enumerate(ledger(package)):
            expected = '\t'.join(row[k] for k in ('text', 'code', 'new_weight'))
            if i >= len(lines) or lines[i] != expected:
                raise ValueError('字典与迁移逐条记录不一致')
            restored.append('\t'.join(row[k] for k in ('text', 'code', 'old_weight')) + '\n')
        if len(restored) != len(lines):
            raise ValueError('字典与迁移记录数量不一致')
        result = (lock['parent_dictionary_header'] + ''.join(restored)).encode('utf-8')
    elif name == 'provenance.tsv.gz':
        reader = csv.DictReader(io.StringIO(data.decode('utf-8')), delimiter='\t')
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        count = 0
        for entry in ledger(package):
            row = next(reader, None)
            if row is None or [row[k] for k in ('text', 'code', 'weight', 'output_line')] != [entry[k] for k in ('text', 'code', 'new_weight', 'dictionary_line')]:
                raise ValueError('来源表与迁移记录不一致')
            change_id = ';'.join(x for x in (entry['old_change_id'], lock['id']) if x)
            if row['change_id'] != change_id:
                raise ValueError('历史修改标识未被完整保留')
            row.update(weight=entry['old_weight'], output_line=entry['old_dictionary_line'], change_id=entry['old_change_id'])
            writer.writerow(row)
            count += 1
        if not count or next(reader, None) is not None:
            raise ValueError('来源表条数不一致')
        result = stream.getvalue().encode('utf-8')
    elif name == 'changes.json.gz':
        suffix = lock['changes_suffix'].encode('utf-8')
        if not data.endswith(suffix):
            raise ValueError('历史修改记录的迁移附注不一致')
        result = data[:-len(suffix)] + b'}\n'
    else:
        raise ValueError('不支持的迁移文件：' + name)
    if sha(result) != spec['before_sha256']:
        raise ValueError('重建迁移前文件失败：' + name)
    return result


def validate(package):
    lock = source_lock(package)
    if sha((package / MIGRATION / 'records.tsv.gz').read_bytes()) != lock['records_sha256']:
        raise ValueError('迁移逐条记录哈希不一致')
    essay = package / (VOCABULARY + '.txt')
    essay_data = simplified_characters.restore_parent(package, essay.name)
    if sha(essay_data) != lock['essay_sha256']:
        raise ValueError('简体词频与来源锁不一致')
    frequency = {t: int(w) for t, w in (line.split('\t') for line in essay_data.decode('utf-8').splitlines())}
    data = simplified_characters.restore_parent(package, 'wahoo_main.dict.yaml')
    header, body = data.decode('utf-8').split('\n...\n', 1)
    if 'use_preset_vocabulary: true' not in header.splitlines() or 'vocabulary: ' + VOCABULARY not in header.splitlines():
        raise ValueError('简体主表未明确加载独立词频')
    restored = restore_parent(package, 'wahoo_main.dict.yaml', data)
    del restored
    lines = body.splitlines()
    old_max = {}
    readings = {}
    expected_essay_lines = {text: i for i, text in enumerate(frequency, 1)}
    header_lines = len(header.splitlines()) + 1
    for i, row in enumerate(ledger(package)):
        text, code = row['text'], row['code']
        if text not in frequency or any(c.isdecimal() for c in text):
            raise ValueError('词频缺失或词条含数字：' + text)
        old = int(row['old_weight'])
        expected = percentage(old, frequency[text])
        if row['new_weight'] != expected or lines[i] != '\t'.join((text, code, expected)):
            raise ValueError('百分比或空权重没有保留原值关系：' + text)
        if int(row['dictionary_line']) != header_lines + i + 1 or int(row['old_dictionary_line']) != header_lines + i:
            raise ValueError('字典行号映射无效')
        if int(row['essay_line']) != expected_essay_lines[text]:
            raise ValueError('词频行号映射无效')
        old_max[text] = max(old_max.get(text, 0), old)
        key = (text, code)
        if key in readings:
            raise ValueError('字音记录重复')
        readings[key] = expected
    if old_max != frequency or len(readings) != len(lines):
        raise ValueError('词频未恰好覆盖完整主表或不是同词最大旧值')
    if (package / simplified_characters.MIGRATION / 'source.lock.json').exists():
        historical = simplified_characters.validate(package)
        import simplified_mixed_admission
        if (package / simplified_mixed_admission.METADATA / "source.lock.json").exists():
            current = simplified_mixed_admission.validate(package)
            import simplified_compaction
            if (package / simplified_compaction.METADATA / 'source.lock.json').exists():
                return simplified_compaction.validate(package)
            return current
        return historical
    return {'records': len(lines), 'words': len(frequency), 'percentage_records': sum(bool(v) for v in readings.values())}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    args = parser.parse_args()
    print(json.dumps(validate(ROOT / 'candidates/wahoo_main'), ensure_ascii=False))
