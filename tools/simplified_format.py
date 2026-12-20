"""简体空权重第三列的精确格式修订与历史还原。"""
import hashlib
import gzip
import json
import simplified_mixed_admission

METADATA = 'metadata/empty-weight-format-20261220.json'
DICTIONARY = 'wahoo_main.dict.yaml'
HEADER_METADATA = 'metadata/header-defaults-20261220.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_header(package, name, data):
    data = simplified_mixed_admission.restore_parent(package, name, data)
    path = package / HEADER_METADATA
    if not path.exists():
        return data
    revision = json.loads(path.read_text(encoding='utf-8'))
    spec = revision['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    if name == DICTIONARY:
        lines = data.decode('utf-8').splitlines(keepends=True)
        for row in revision['removed_header_lines']:
            lines.insert(row['line'] - 1, row['raw'])
        restored = ''.join(lines).encode('utf-8')
    elif name == 'provenance.tsv.gz':
        lines = data.splitlines(keepends=True)
        column = lines[0].rstrip(b'\n').split(b'\t').index(b'output_line')
        for i in range(1, len(lines)):
            fields = lines[i].split(b'\t')
            fields[column] = str(int(fields[column]) + revision['line_offset']).encode('ascii')
            lines[i] = b'\t'.join(fields)
        restored = b''.join(lines)
    else:
        raise ValueError('不支持的字典头部修订文件')
    if sha(restored) != spec['before_sha256']:
        raise ValueError('无法还原简体头部修订：' + name)
    return restored


def validate_header(package):
    path = package / HEADER_METADATA
    if not path.exists():
        return
    revision = json.loads(path.read_text(encoding='utf-8'))
    for name, spec in revision['files'].items():
        data = (package / name).read_bytes()
        if name.endswith('.gz'):
            data = gzip.decompress(data)
        data = simplified_mixed_admission.restore_parent(package, name, data)
        if sha(data) != spec['after_sha256']:
            raise ValueError('简体头部修订哈希不一致：' + name)
        restore_header(package, name, data)
    header = (package / DICTIONARY).read_text(encoding='utf-8').split('\n...\n', 1)[0]
    if any(line.startswith(('columns:', 'use_preset_vocabulary:')) for line in header.splitlines()):
        raise ValueError('简体主库应省略冗余的默认声明')
    if 'vocabulary: wahoo_simplified_essay' not in header.splitlines():
        raise ValueError('简体主库缺少独立词频引用')


def restore_parent(package, name, data):
    data = restore_header(package, name, data)
    path = package / METADATA
    if name != DICTIONARY or not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))
    if sha(data) != spec['after_sha256']:
        # 更早阶段的文件继续交由对应的历史来源锁核验。
        return data
    lines = data.decode('utf-8').splitlines(keepends=True)
    for first, last in spec['line_ranges']:
        for index in range(first - 1, last):
            line = lines[index]
            if not line.endswith('\n') or len(line[:-1].split('\t')) != 2:
                raise ValueError('空权重格式修订行不匹配')
            lines[index] = line[:-1] + '\t\n'
    restored = ''.join(lines).encode('utf-8')
    if sha(restored) != spec['before_sha256']:
        raise ValueError('无法精确还原空权重格式修订')
    return restored


def validate(package):
    validate_header(package)
    path = package / METADATA
    if not path.exists():
        return
    spec = json.loads(path.read_text(encoding='utf-8'))
    data = restore_header(package, DICTIONARY, (package / DICTIONARY).read_bytes())
    if sha(data) != spec['after_sha256']:
        raise ValueError('简体空权重格式与来源锁不一致')
    rows = data.decode('utf-8').split('\n...\n', 1)[1].splitlines()
    if any(len(r.split('\t')) not in (2, 3) or r.endswith('\t') for r in rows):
        raise ValueError('简体主库存在多余空权重列或无效列数')
    restore_parent(package, DICTIONARY, data)
