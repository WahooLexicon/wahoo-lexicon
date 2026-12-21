"""繁体整词显式编码、精确来源校验及历史快照还原。"""
import csv
import hashlib
import io
import json
import traditional_official_readings
from pathlib import Path

METADATA = 'metadata/explicit-word-readings-20261221.json'
TARGETS = {'開始': 'kai shi', '專業': 'zhuan ye', '企業': 'qi ye',
           '于丹': 'yu dan', '新余': 'xin yu'}
ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_parent(package, name, data):
    data = traditional_official_readings.restore_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    suffix = spec['appended'].encode('utf-8')
    if not suffix or not data.endswith(suffix):
        raise ValueError('整词编码追加内容不匹配：' + name)
    parent = data[:-len(suffix)]
    if sha(parent) != spec['before_sha256']:
        raise ValueError('整词编码修订无法还原：' + name)
    return parent


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('整词编码修订文件范围不正确')
    records = revision['records']
    if len(records) != len(TARGETS) or {r['text']: r['code'] for r in records} != TARGETS:
        raise ValueError('整词编码修订范围不正确')
    for name, spec in revision['files'].items():
        data = traditional_official_readings.restore_parent(package, name, (package / name).read_bytes())
        if sha(data) != spec['after_sha256']:
            raise ValueError('整词编码修订当前文件不匹配：' + name)
        restore_parent(package, name, data)
    evidence = {}
    for name, source in revision['sources'].items():
        raw = (ROOT / source['path']).read_bytes()
        if sha(raw) != source['sha256']:
            raise ValueError('整词编码原始来源不匹配：' + name)
        evidence[name] = raw.decode('utf-8-sig').splitlines()
    essay = (package / 'wahoo_traditional_essay.txt').read_bytes()
    if sha(essay) != revision['unchanged_essay_sha256']:
        raise ValueError('整词编码修订不应修改基础词频')
    frequencies = dict(line.split('\t') for line in essay.decode('utf-8').splitlines())
    lines = traditional_official_readings.restore_parent(package, dictionary, (package / dictionary).read_bytes()).decode('utf-8').splitlines()
    parent = restore_parent(package, dictionary, (package / dictionary).read_bytes()).decode('utf-8')
    parent_words = {line.split('\t')[0] for line in parent.split('\n...\n', 1)[1].splitlines() if line and not line.startswith('#')}
    provenance = list(csv.DictReader(io.StringIO((package / 'provenance.tsv').read_text(encoding='utf-8')), delimiter='\t'))
    by_line = {int(row['output_line']): row for row in provenance}
    for record in records:
        text, code = record['text'], record['code']
        if text in parent_words or record['weight'] != '':
            raise ValueError('整词编码不得覆盖旧记录或新增固定权重')
        expected = text + '\t' + code
        if lines[record['dictionary_line'] - 1] != expected:
            raise ValueError('整词编码或空权重格式不符合修订')
        row = by_line[record['dictionary_line']]
        if (row['output_text'], row['code'], row['selected_weight']) != (text, code, ''):
            raise ValueError('整词来源映射不一致')
        if row['change_ids'] != record['source_id']:
            raise ValueError('整词来源标识不一致')
        if frequencies.get(text) != record['base_frequency']:
            raise ValueError('整词基础词频不一致')
        origin = record['original_essay']
        if evidence['essay'][origin['line'] - 1] != origin['raw'] or origin['raw'].split('\t')[0] != text:
            raise ValueError('整词原始词频来源不一致')
        if len(record['character_evidence']) != len(text) or len(code.split()) != len(text):
            raise ValueError('整词字音来源不完整')
        for char, syllable, item in zip(text, code.split(), record['character_evidence']):
            if evidence['luna-pinyin'][item['line'] - 1] != item['raw'] or item['raw'].split('\t')[:2] != [char, syllable]:
                raise ValueError('整词字音原始来源不一致')
    body = lines[lines.index('...') + 1:]
    keys = [tuple(line.split('\t')[:2]) for line in body if line and not line.startswith('#')]
    if len(keys) != len(set(keys)):
        raise ValueError('整词修订产生重复字音')
    return {'explicit_word_readings': len(records), 'base_frequencies_changed': 0}
