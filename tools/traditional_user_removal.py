"""用户指定四条繁体读音与共用词频的精确删除、校验及历史还原。"""
import hashlib
import json
import traditional_character_replacement

METADATA = 'metadata/user-reading-frequency-removal-20261220.json'
TARGETS = {('籲', 'a'), ('確', 'jiao'), ('臺', 'si'), ('業', 'qiu')}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = traditional_character_replacement.restore_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    lines = data.decode('utf-8').splitlines(keepends=True)
    shifted = spec.get('shift_output_lines_after_deleting', [])
    if shifted:
        column = lines[0].rstrip('\n').split('\t').index('output_line')
        for i in range(1, len(lines)):
            fields = lines[i].rstrip('\n').split('\t')
            number = int(fields[column])
            for removed in shifted:
                if number >= removed:
                    number += 1
            fields[column] = str(number)
            lines[i] = '\t'.join(fields) + '\n'
    for record in spec['removed']:
        lines.insert(record['line'] - 1, record['raw'])
    restored = ''.join(lines).encode('utf-8')
    if sha(restored) != spec['before_sha256']:
        raise ValueError('四条删除无法还原原文件：' + name)
    return restored


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    essay = 'wahoo_traditional_essay.txt'
    if set(revision['files']) != {dictionary, essay, 'provenance.tsv', 'essay.provenance.tsv'}:
        raise ValueError('四条删除文件范围不正确')
    for name, spec in revision['files'].items():
        data = traditional_character_replacement.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256'] or len(spec['removed']) != 4:
            raise ValueError('四条删除当前文件不匹配：' + name)
        restore_parent(package, name, data)
    removed = [r['raw'].rstrip('\n').split('\t') for r in revision['files'][dictionary]['removed']]
    if {tuple(r[:2]) for r in removed} != TARGETS:
        raise ValueError('删除的读音超出用户指定范围')
    removed_freq = dict(r['raw'].rstrip('\n').split('\t') for r in revision['files'][essay]['removed'])
    if removed_freq != {'籲': '820', '確': '1695', '臺': '11268', '業': '6408'}:
        raise ValueError('删除的词频超出用户指定范围')
    current = (package / dictionary).read_text(encoding='utf-8').split('\n...\n', 1)[1]
    keys = {tuple(line.split('\t')[:2]) for line in current.splitlines() if line}
    frequencies = dict(line.split('\t') for line in (package / essay).read_text(encoding='utf-8').splitlines())
    if keys & TARGETS or frequencies.keys() & removed_freq.keys():
        raise ValueError('用户指定记录仍存在')
    for text in removed_freq:
        if not any(t == text for t, code in keys):
            raise ValueError('误删了同字其他读音：' + text)
    return {'removed_readings': 4, 'removed_base_frequencies': 4}
