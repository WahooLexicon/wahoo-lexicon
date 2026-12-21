"""核验经用户授权的繁体混合词转简体补充及基础词频复制，保留历史快照。"""
import csv
import gzip
import hashlib
import io
import json
import re
import symbol_admission

METADATA = 'metadata/mixed-admission-20261220'
DICTIONARY = 'wahoo_main.dict.yaml'
ESSAY = 'wahoo_simplified_essay.txt'
PROVENANCE = 'provenance.tsv.gz'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(package, name):
    data = (package / name).read_bytes()
    data = gzip.decompress(data) if name.endswith('.gz') else data
    return symbol_admission.restore_parent(package, name, data)


def source_lock(package):
    return json.loads((package / METADATA / 'source.lock.json').read_text(encoding='utf-8'))


def records(package):
    return json.loads((package / METADATA / 'records.json').read_text(encoding='utf-8'))


def restore_parent(package, name, data):
    """撤销本轮追加及词频覆盖；历史阶段输入留给各自来源锁验证。"""
    data = symbol_admission.restore_parent(package, name, data)
    if not (package / METADATA / 'source.lock.json').exists():
        return data
    spec = source_lock(package)['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    # 词频值长度可变化，不能按旧字节长度直接截取；追加段使用锁定长度定位。
    size = spec['suffix_bytes']
    suffix = data[-size:] if size else b''
    if sha(suffix) != spec['suffix_sha256']:
        raise ValueError('新增混合词记录与来源锁不一致：' + name)
    prefix = data[:-size] if size else data
    if spec.get('edits'):
        lines = prefix.decode('utf-8').splitlines(keepends=True)
        for edit in spec['edits']:
            index = edit['line'] - 1
            if lines[index] != edit['after']:
                raise ValueError('复制词频的当前记录不匹配')
            lines[index] = edit['before']
        prefix = ''.join(lines).encode('utf-8')
    if sha(prefix) != spec['before_sha256']:
        raise ValueError('无法还原混合词补充前文件：' + name)
    return prefix


def validate(package):
    lock = source_lock(package)
    if sha((package / METADATA / 'records.json').read_bytes()) != lock['records_sha256']:
        raise ValueError('混合词补充逐条记录哈希不一致')
    before = {}
    for name, spec in lock['files'].items():
        data = read_bytes(package, name)
        if sha(data) != spec['after_sha256'] or len(data) != spec['after_bytes']:
            raise ValueError('混合词补充当前文件哈希不一致：' + name)
        before[name] = restore_parent(package, name, data)
    entries = records(package)
    if len(entries) != 263 or len({r['converted_text'] for r in entries}) != 263:
        raise ValueError('本批必须完整覆盖263个不同转换词形')
    current = read_bytes(package, DICTIONARY).decode('utf-8').splitlines()
    original = before[DICTIONARY].decode('utf-8').splitlines()
    body_start = current.index('...') + 1
    parent_words = {r.split('\t')[0] for r in original[original.index('...') + 1:]}
    essay_lines = before[ESSAY].decode('utf-8').splitlines(keepends=True)
    old_frequency = {r.split('\t')[0]: int(r.split('\t')[1]) for r in essay_lines}
    positions = {r.split('\t')[0]: i for i, r in enumerate(essay_lines)}
    added_dictionary, added_essay = [], []
    added_entries = {}
    for entry in entries:
        text = entry['converted_text']
        output = current[entry['output_line'] - 1]
        if output != entry['output_record'] or output.split('\t')[0] != text:
            raise ValueError('转换词与主库对应记录不一致：' + text)
        if len(output.split('\t')) != 2:
            raise ValueError('英文／混合词不得新增固定或百分比权重')
        source_text = entry['source_record'].split('\t')[0]
        frequency = entry['frequency']
        if (frequency['source_text'] != source_text
                or frequency['source_essay_record'] != source_text + '\t' + str(frequency['value'])
                or frequency['source_provenance']['output_text'] != source_text
                or int(frequency['source_provenance']['selected_weight']) != frequency['value']):
            raise ValueError('复制词频与精确繁体来源不一致：' + text)
        if frequency['previous_simplified_value'] != old_frequency.get(text):
            raise ValueError('未保留原简体词频：' + text)
        target = text + '\t' + str(frequency['value']) + '\n'
        if entry['operation'] == 'append':
            if text in parent_words or output != text + '\t' + entry['converted_code']:
                raise ValueError('新增词重复或编码不符：' + text)
            if entry['output_line'] != len(original) + len(added_dictionary) + 1:
                raise ValueError('新增记录行号不连续')
            added_dictionary.append(output + '\n')
            added_essay.append(target)
            added_entries[entry['id']] = entry
        elif entry['operation'] == 'keep_existing':
            if text not in parent_words or original[entry['output_line'] - 1] != output:
                raise ValueError('已有简体词形或编码被改写：' + text)
            essay_lines[positions[text]] = target
        else:
            raise ValueError('未知收录操作')
    if len(added_dictionary) != 126:
        raise ValueError('本批新增词数与精确准入不一致')
    if (before[DICTIONARY] + ''.join(added_dictionary).encode('utf-8') != read_bytes(package, DICTIONARY)
            or ''.join(essay_lines + added_essay).encode('utf-8') != read_bytes(package, ESSAY)):
        raise ValueError('本轮修改超出精确授权记录')
    data = read_bytes(package, PROVENANCE)
    if not data.startswith(before[PROVENANCE]):
        raise ValueError('已有简体来源记录被改写')
    header = data.split(b'\n', 1)[0].decode('utf-8') + '\n'
    suffix = data[len(before[PROVENANCE]):].decode('utf-8')
    provenance = list(csv.DictReader(io.StringIO(header + suffix), delimiter='\t'))
    if len(provenance) != len(added_entries) or len({r['admission_id'] for r in provenance}) != len(added_entries):
        raise ValueError('新增逐条来源不完整或重复')
    for row in provenance:
        entry = added_entries[row['admission_id']]
        if (int(row['output_line']) != entry['output_line']
                or '\t'.join((row['text'], row['code'])) != entry['output_record']
                or row['weight'] or row['original_source_code'] != entry['source_record'].split('\t')[1]
                or row['parent_record_id'] != entry['origin']['record_id']):
            raise ValueError('新增来源映射不一致')
    readings = [r.split('\t') for r in current[body_start:]]
    if len({tuple(r[:2]) for r in readings}) != len(readings):
        raise ValueError('主库存在重复词音记录')
    for row in readings:
        if (len(row) not in (2, 3) or any(c.isdecimal() for c in row[0])
                or not re.fullmatch('[a-z]+(?: [a-z]+)*', row[1])
                or len(row) == 3 and (not row[2].endswith('%') or row[2] == '100%')):
            raise ValueError('主库含无效编码、数字文本或权重字段')
    frequency = {t: int(w) for t, w in (line.split('\t') for line in read_bytes(package, ESSAY).decode('utf-8').splitlines())}
    words = {r[0] for r in readings}
    if words - frequency.keys() != {'呣'} or frequency.keys() - words:
        raise ValueError('当前词频覆盖有未声明缺失或多余词')
    return {'records': len(readings), 'words': len(frequency),
            'percentage_records': sum(len(r) == 3 for r in readings), 'unassigned_words': 1}
