"""简体显式词条精简的可逆来源映射与自动编码校验。"""
from collections import defaultdict
import csv
import gzip
import hashlib
import json
import re

METADATA = 'metadata/equivalent-compaction-20261221'
DICTIONARY = 'wahoo_main.dict.yaml'
ESSAY = 'wahoo_simplified_essay.txt'
FIELDS = ['parent_line', 'current_line', 'text', 'code', 'weight', 'storage']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_lock(package):
    return json.loads((package / METADATA / 'source.lock.json').read_text(encoding='utf-8'))


def records(package):
    with gzip.open(package / METADATA / 'records.tsv.gz', 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        if reader.fieldnames != FIELDS:
            raise ValueError('简体精简来源映射字段不正确')
        yield from reader


def raw_record(row):
    return row['text'] + '\t' + row['code'] + ('\t' + row['weight'] if row['weight'] else '')


def reconstruct(package, data):
    """核对当前显式行及每条精确映射，恢复精简前文件。"""
    lock = source_lock(package)
    if sha(data) != lock['dictionary']['after_sha256']:
        raise ValueError('简体精简主表与来源锁不一致')
    archive = package / METADATA / 'records.tsv.gz'
    if sha(archive.read_bytes()) != lock['records_sha256']:
        raise ValueError('简体精简逐条映射哈希不一致')
    header, body = data.decode('utf-8').split('\n...\n', 1)
    if header + '\n...\n' != lock['parent_header']:
        raise ValueError('简体精简不得修改原表头')
    current = body.splitlines()
    offset = len(lock['parent_header'].splitlines())
    old = []
    position = 0
    for index, row in enumerate(records(package), offset + 1):
        if int(row['parent_line']) != index:
            raise ValueError('简体精简历史行号不连续')
        raw = raw_record(row)
        if row['storage'] == 'explicit':
            if (int(row['current_line']) != offset + position + 1
                    or position >= len(current) or current[position] != raw):
                raise ValueError('简体精简当前行号或原记录不一致')
            position += 1
        elif row['storage'] == 'preset':
            if row['current_line'] or row['weight']:
                raise ValueError('自动生成记录不能有当前行号或特定读音权重')
        else:
            raise ValueError('简体精简存在未知存储方式')
        old.append(raw + '\n')
    if position != len(current):
        raise ValueError('简体精简存在未登记的显式记录')
    parent = (lock['parent_header'] + ''.join(old)).encode('utf-8')
    if sha(parent) != lock['dictionary']['before_sha256']:
        raise ValueError('无法逐字节还原简体精简前主表')
    return parent


def restore_parent(package, name, data):
    """更早历史输入原样通过，仅还原本轮锁定的简体字典。"""
    path = package / METADATA / 'source.lock.json'
    if name != DICTIONARY or not path.exists():
        return data
    if sha(data) != source_lock(package)['dictionary']['after_sha256']:
        return data
    return reconstruct(package, data)


def make_encoder(rows, frequency):
    """对应ScriptEncoder：单音节片段、5%筛音、最长片段优先、32条路径。"""
    words = defaultdict(list)
    for text, code, weight in rows:
        if re.search('[A-Za-z]', text) or len(code.split()) != 1:
            continue
        value = frequency.get(text, 0)
        if weight:
            if not weight.endswith('%'):
                raise ValueError('简体主表不得新增固定权重')
            value *= float(weight[:-1]) / 100.0
        words[text].append((code, value))
    translations = {text: [code for code, weight in sorted(values)
                           if not weight < sum(v for _, v in values) * 0.05]
                    for text, values in words.items()}
    lengths = sorted({len(text) for text in words}, reverse=True)

    def encode(text):
        if len(text) > 32:
            return []
        result = []

        def dfs(position, code):
            if position == len(text):
                result.append(' '.join(code))
                return
            for size in lengths:
                if position + size > len(text):
                    continue
                for syllable in translations.get(text[position:position + size], []):
                    dfs(position + size, code + [syllable])
                    if len(result) >= 32:
                        return
        dfs(0, [])
        return result
    return encode


def validate(package):
    lock = source_lock(package)
    if lock['baseline'] != 'simplified':
        raise ValueError('简体精简来源基线错误')
    current = (package / DICTIONARY).read_bytes()
    parent = reconstruct(package, current)
    for name, digest in lock['unchanged_files'].items():
        if sha((package / name).read_bytes()) != digest:
            raise ValueError('简体精简不得改变词频或历史来源：' + name)
    frequency = {}
    for line in (package / ESSAY).read_text(encoding='utf-8').splitlines():
        text, weight = line.split('\t')
        if text in frequency or not weight.isascii() or not weight.isdecimal() or any(c.isdecimal() for c in text):
            raise ValueError('简体基础词频格式、唯一性或文本无效')
        frequency[text] = int(weight)
    rows = []
    for line in current.decode('utf-8').split('\n...\n', 1)[1].splitlines():
        fields = line.split('\t')
        if (len(fields) not in (2, 3) or not fields[0]
                or any(c.isdecimal() for c in fields[0])
                or not re.fullmatch('[a-z]+(?: [a-z]+)*', fields[1])
                or len(fields) == 3 and (not fields[2] or not fields[2].endswith('%'))):
            raise ValueError('简体精简主表字段无效')
        rows.append(tuple(fields) if len(fields) == 3 else (*fields, ''))
    if len({row[:2] for row in rows}) != len(rows):
        raise ValueError('简体精简主表存在重复字音')
    explicit = {row[0] for row in rows}
    encoder = make_encoder(rows, frequency)
    expected = defaultdict(list)
    mappings = list(records(package))
    historical = parent.decode('utf-8').splitlines()
    with gzip.open(package / 'provenance.tsv.gz', 'rt', encoding='utf-8', newline='') as stream:
        provenance = csv.DictReader(stream, delimiter='\t')
        count = 0
        for row in provenance:
            if count >= len(mappings):
                raise ValueError('简体历史来源多于精确映射')
            mapping = mappings[count]
            if ([row[k] for k in ('output_line', 'text', 'code', 'weight')]
                    != [mapping[k] for k in ('parent_line', 'text', 'code', 'weight')]
                    or historical[int(row['output_line']) - 1] != raw_record(mapping)):
                raise ValueError('简体精简映射未指向原始逐条来源')
            count += 1
    if count != len(mappings):
        raise ValueError('简体历史来源缺少精确记录')
    for row in mappings:
        if row['storage'] != 'preset':
            continue
        text, code = row['text'], row['code']
        if (text in explicit or text not in frequency or len(code.split()) == 1
                or re.search('[A-Za-z]', text) or row['weight']):
            raise ValueError('简体移出记录不能等价自动生成：' + text)
        expected[text].append(code)
    for text, codes in expected.items():
        generated = encoder(text)
        if len(generated) != len(codes) or set(generated) != set(codes):
            raise ValueError('简体自动编码有缺失、增音或重复路径：' + text)
    original_texts = explicit | expected.keys()
    if original_texts - frequency.keys() != {'呣'} or frequency.keys() - original_texts:
        raise ValueError('简体精简后词频覆盖与历史集合不一致')
    actual = {'explicit_records': len(rows), 'preset_records': sum(map(len, expected.values())),
              'preset_texts': len(expected), 'frequency_texts': len(frequency)}
    if actual != lock['counts']:
        raise ValueError('简体精简清单数量不一致')
    return dict(records=len(rows), words=len(frequency),
                percentage_records=sum(bool(row[2]) for row in rows),
                unassigned_words=1, compiled_records=len(mappings), **actual)
