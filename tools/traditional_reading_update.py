"""2026年12月21日用户指定的26条权重审核与徵 cheng准入。"""
import hashlib
import json
import traditional_word_readings

METADATA = 'metadata/user-reading-update-20261221.json'
YU_METADATA = 'metadata/user-yu-reading-fix-20261221.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = restore_yu_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    suffix = spec['appended'].encode('utf-8')
    if not suffix or not data.endswith(suffix):
        raise ValueError('读音修订追加记录不匹配：' + name)
    lines = data[:-len(suffix)].decode('utf-8').splitlines(keepends=True)
    for change in spec['changes']:
        index = change['line'] - 1
        if lines[index] != change['after']:
            raise ValueError('读音修订行不匹配：' + name)
        lines[index] = change['before']
    result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('读音修订无法还原：' + name)
    return result


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if set(revision['files']) != {dictionary, 'provenance.tsv'} or len(revision['records']) != 26:
        raise ValueError('读音修订文件或记录范围不正确')
    for name, spec in revision['files'].items():
        data = restore_yu_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 23:
            raise ValueError('读音修订当前文件不匹配：' + name)
        restore_parent(package, name, data)
    if revision['files'][dictionary]['appended'] != '徵\tcheng\t1.00%\n':
        raise ValueError('新增读音不符合授权')
    lines = restore_yu_parent(package, dictionary, (package / dictionary).read_bytes()).decode('utf-8').splitlines()
    for row in revision['records']:
        if lines[row['dictionary_line'] - 1] != '\t'.join([row['text'], row['code'], row['after_weight']]):
            raise ValueError('百分比与用户表格不一致')
    for change in revision['files'][dictionary]['changes']:
        if change['before'].rstrip('\n').split('\t')[:2] != change['after'].rstrip('\n').split('\t')[:2]:
            raise ValueError('权重修改改变了词形或读音')
    keys = [tuple(line.split('\t')[:2]) for line in lines[lines.index('...') + 1:] if line]
    if len(keys) != len(set(keys)):
        raise ValueError('出现重复字音')
    if sha((package / 'wahoo_traditional_essay.txt').read_bytes()) != revision['unchanged_essay_sha256']:
        raise ValueError('此次修订不应修改基础词频')
    return {'reviewed_readings': 26, 'changed_records': 23, 'unchanged_records': 3, 'added_readings': 1}


def restore_yu_parent(package, name, data):
    data = traditional_word_readings.restore_parent(package, name, data)
    path = package / YU_METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    lines = data.decode('utf-8').splitlines(keepends=True)
    for change in spec['changes']:
        index = change['line'] - 1
        if lines[index] != change['after']:
            raise ValueError('余读音修订行不匹配：' + name)
        lines[index] = change['before']
    result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('余读音修订无法还原：' + name)
    return result


def validate_yu(package):
    revision = json.loads((package / YU_METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('余读音修订文件范围不正确')
    for name, spec in revision['files'].items():
        data = traditional_word_readings.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 2:
            raise ValueError('余读音修订文件不匹配：' + name)
        restore_yu_parent(package, name, data)
    expected = [
        {'line': 7300, 'before': '余\ttu\t0.02%\n', 'after': '余\txu\t0.02%\n'},
        {'line': 7301, 'before': '余\txu\t99.98%\n', 'after': '余\tyu\t99.98%\n'},
    ]
    if revision['files'][dictionary]['changes'] != expected:
        raise ValueError('余读音修订超出用户指定范围')
    if sha((package / 'wahoo_traditional_essay.txt').read_bytes()) != revision['unchanged_essay_sha256']:
        raise ValueError('余读音修订不应改变基础词频')
    return {'changed_readings': 2}
