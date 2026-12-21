"""用户审核表中当前仍收录的49条读音百分比修订。"""
import hashlib
import json
import traditional_reading_update

METADATA = 'metadata/user-percentage-update-20261220.json'
FOLLOWUP_METADATA = 'metadata/user-four-percent-clear-20261220.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = restore_followup(package, name, data)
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
            raise ValueError('百分比修订行不匹配：' + name)
        lines[index] = change['before']
    result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('百分比修订无法还原：' + name)
    return result


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('百分比修订文件范围不正确')
    if len(revision['records']) != 49:
        raise ValueError('百分比修订审核记录数不正确')
    for name, spec in revision['files'].items():
        data = restore_followup(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 41:
            raise ValueError('百分比修订当前文件不匹配：' + name)
        restore_parent(package, name, data)
    lines = restore_followup(package, dictionary, (package / dictionary).read_bytes()).decode('utf-8').splitlines()
    for row in revision['records']:
        fields = lines[row['dictionary_line'] - 1].split('\t')
        expected = [row['text'], row['code']] + ([row['after_weight']] if row['after_weight'] else [])
        if fields != expected:
            raise ValueError('百分比修订与审核表不一致')
    for change in revision['files'][dictionary]['changes']:
        if change['before'].rstrip('\n').split('\t')[:2] != change['after'].rstrip('\n').split('\t')[:2]:
            raise ValueError('百分比修订改动了词形或拼音')
    if sha((package / 'wahoo_traditional_essay.txt').read_bytes()) != revision['unchanged_essay_sha256']:
        raise ValueError('百分比修订不应改变基础词频')
    return {'reviewed_readings': 49, 'changed_percentages': 20, 'cleared_percentages': 21, 'unchanged': 8}


def restore_followup(package, name, data):
    data = traditional_reading_update.restore_parent(package, name, data)
    path = package / FOLLOWUP_METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    lines = data.decode('utf-8').splitlines(keepends=True)
    for change in spec['changes']:
        index = change['line'] - 1
        if lines[index] != change['after']:
            raise ValueError('百分比修订行不匹配：' + name)
        lines[index] = change['before']
    result = ''.join(lines).encode('utf-8')
    if sha(result) != spec['before_sha256']:
        raise ValueError('百分比修订无法还原：' + name)
    return result


def validate_followup(package):
    revision = json.loads((package / FOLLOWUP_METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    expected = {('業', 'ye'): '100%', ('臺', 'tai'): '99.98%', ('籲', 'yu'): '99.98%', ('確', 'que'): '100.00%'}
    if set(revision['files']) != {dictionary, 'provenance.tsv'} or len(revision['records']) != 4:
        raise ValueError('四条百分比清空范围不正确')
    if {(r['text'], r['code']): r['before_weight'] for r in revision['records']} != expected:
        raise ValueError('四条百分比清空记录不正确')
    for name, spec in revision['files'].items():
        data = traditional_reading_update.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 4:
            raise ValueError('四条百分比清空文件不匹配：' + name)
        restore_followup(package, name, data)
    for row, change in zip(revision['records'], revision['files'][dictionary]['changes']):
        base = row['text'] + '\t' + row['code']
        if row['after_weight'] or change['before'] != base + '\t' + row['before_weight'] + '\n' or change['after'] != base + '\n':
            raise ValueError('四条百分比清空改动了字形或读音')
    if sha((package / 'wahoo_traditional_essay.txt').read_bytes()) != revision['unchanged_essay_sha256']:
        raise ValueError('四条百分比清空不应修改基础词频')
    return {'cleared_percentages': 4}
