"""用户指定膻 tan 改 shan 的精确修订与历史还原。"""
import hashlib
import json
import traditional_compaction

METADATA = 'metadata/user-shan-reading-fix-20261221.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = traditional_compaction.restore_parent(package, name, data)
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
            raise ValueError('膻读音修订行不匹配：' + name)
        lines[index] = change['before']
    parent = ''.join(lines).encode('utf-8')
    if sha(parent) != spec['before_sha256']:
        raise ValueError('膻读音修订无法还原：' + name)
    return parent


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if revision['baseline'] != 'traditional' or set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('膻读音修订范围不正确')
    for name, spec in revision['files'].items():
        data = traditional_compaction.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['changes']) != 1:
            raise ValueError('膻读音修订文件不匹配：' + name)
        restore_parent(package, name, data)
    change = revision['files'][dictionary]['changes'][0]
    if (change['before'], change['after']) != ('膻\ttan\t100.00%\n', '膻\tshan\t100.00%\n'):
        raise ValueError('膻读音或百分比超出用户授权')
    provenance = revision['files']['provenance.tsv']['changes'][0]
    before = provenance['before'].rstrip('\n').split('\t')
    after = provenance['after'].rstrip('\n').split('\t')
    expected = before.copy()
    if len(before) != 9 or before[3:6] != ['膻', 'tan', '100.00%'] or int(before[6]) != change['line']:
        raise ValueError('膻原来源行不匹配')
    expected[4] = 'shan'
    expected[8] = ';'.join(filter(None, [before[8], 'user-shan-reading-fix-20261221']))
    if after != expected:
        raise ValueError('膻来源更新超出指定范围')
    lines = traditional_compaction.restore_parent(package, dictionary, (package / dictionary).read_bytes()).decode('utf-8').splitlines()
    if [x for x in lines if x.startswith('膻\t')] != ['膻\tdan\t0.00%', '膻\tshan\t100.00%']:
        raise ValueError('膻的其他读音或权重发生变化')
    if sha((package / 'wahoo_traditional_essay.txt').read_bytes()) != revision['unchanged_essay_sha256']:
        raise ValueError('膻读音修订不得改变基础词频')
    return {'changed_readings': 1, 'weights_changed': 0}
