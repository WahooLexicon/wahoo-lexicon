"""用户审核表指定的23条繁体字形替换及可逆来源校验。"""
import hashlib
import json
import traditional_percentage_update

METADATA = 'metadata/user-character-replacement-20261220.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = traditional_percentage_update.restore_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    lines = data.decode('utf-8').splitlines(keepends=True)
    for change in spec['changes']:
        index = change['line'] - 1
        if lines[index] != change['after']:
            raise ValueError('字形替换行不匹配：' + name)
        lines[index] = change['before']
    result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('字形替换无法还原：' + name)
    return result


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('字形替换文件范围不正确')
    records = revision['records']
    if len(records) != 23 or len({r['after_text'] for r in records}) != 18:
        raise ValueError('字形替换记录数不正确')
    for name, spec in revision['files'].items():
        data = traditional_percentage_update.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 23:
            raise ValueError('字形替换当前文件不匹配：' + name)
        restore_parent(package, name, data)
    changes = revision['files'][dictionary]['changes']
    for record, change in zip(records, changes):
        before = change['before'].rstrip('\n').split('\t')
        after = change['after'].rstrip('\n').split('\t')
        if before[0] != record['before_text'] or after[0] != record['after_text'] or before[1:] != after[1:]:
            raise ValueError('字形替换改动了拼音或权重')
        if after[1] != record['code'] or (after[2] if len(after) > 2 else '') != record['weight']:
            raise ValueError('字形替换与审核表不一致')
    essay = (package / 'wahoo_traditional_essay.txt').read_bytes()
    if sha(essay) != revision['unchanged_essay_sha256']:
        raise ValueError('字形替换不应改变基础词频')
    body = (package / dictionary).read_text(encoding='utf-8').split('\n...\n', 1)[1]
    keys = [tuple(line.split('\t')[:2]) for line in body.splitlines() if line]
    if len(keys) != len(set(keys)):
        raise ValueError('字形替换产生重复字音')
    return {'replaced_readings': 23, 'replacement_characters': 18}
