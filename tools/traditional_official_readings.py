"""繁体十九词的整词读音来源、精确追加校验及历史快照还原。"""
import csv
import hashlib
import io
import json
import re
import unicodedata
import traditional_missing_readings
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
METADATA = 'metadata/official-word-readings-20261221.json'
TARGETS = {
    '天台': 'tian tai', '天台山': 'tian tai shan', '天台縣': 'tian tai xian',
    '淳于': 'chun yu', '于右任': 'yu you ren', '天台宗': 'tian tai zong',
    '于斌': 'yu bin', '于于': 'yu yu', '于徐': 'yu xu', '友于': 'you yu',
    '淳于髡': 'chun yu kun', '淳于意': 'chun yu yi', '君子于役': 'jun zi yu yi',
    '刑于': 'xing yu', '伊于胡底': 'yi yu hu di', '叔于田': 'shu yu tian',
    '天台女': 'tian tai nv', '大叔于田': 'da shu yu tian',
    '劉阮上天台': 'liu ruan shang tian tai',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalize_pinyin(text):
    # ü先转换为v，再移除声调，避免nǚ误变为nu。
    text = unicodedata.normalize('NFD', text.lower()).replace('u\u0308', 'v')
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


def restore_parent(package, name, data):
    data = traditional_missing_readings.restore_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    suffix = spec['appended'].encode('utf-8')
    if not suffix or not data.endswith(suffix):
        raise ValueError('十九词追加内容不匹配：' + name)
    parent = data[:-len(suffix)]
    if sha(parent) != spec['before_sha256']:
        raise ValueError('十九词修订无法还原：' + name)
    return parent


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if revision['baseline'] != 'traditional' or set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('十九词修订文件或基线不正确')
    records = revision['records']
    if len(records) != len(TARGETS) or {r['text']: r['code'] for r in records} != TARGETS:
        raise ValueError('十九词修订范围不正确')
    current = {name: traditional_missing_readings.restore_parent(package, name, (package / name).read_bytes()) for name in revision['files']}
    for name, spec in revision['files'].items():
        if sha(current[name]) != spec['after_sha256']:
            raise ValueError('十九词修订当前文件不匹配：' + name)
        restore_parent(package, name, current[name])
    source = revision['essay_source']
    raw = (ROOT / source['path']).read_bytes()
    if sha(raw) != source['sha256']:
        raise ValueError('十九词原始词频来源不匹配')
    original = raw.decode('utf-8-sig').splitlines()
    essay = (package / 'wahoo_traditional_essay.txt').read_bytes()
    if sha(essay) != revision['unchanged_essay_sha256']:
        raise ValueError('十九词修订不应修改基础词频')
    frequencies = dict(line.split('\t') for line in essay.decode('utf-8').splitlines())
    parent = restore_parent(package, dictionary, current[dictionary]).decode('utf-8')
    parent_words = {line.split('\t')[0] for line in parent.split('\n...\n', 1)[1].splitlines() if line and not line.startswith('#')}
    lines = current[dictionary].decode('utf-8').splitlines()
    provenance = list(csv.DictReader(io.StringIO(current['provenance.tsv'].decode('utf-8')), delimiter='\t'))
    by_line = {int(row['output_line']): row for row in provenance}
    if revision['files'][dictionary]['appended'] != ''.join(r['text'] + '\t' + r['code'] + '\n' for r in records):
        raise ValueError('十九词追加范围超出逐条记录')
    for index, record in enumerate(records, 1):
        text, code = record['text'], record['code']
        if text in parent_words or record['weight'] != '' or record['dictionary_line'] != len(parent.splitlines()) + index:
            raise ValueError('十九词不得覆盖旧词、填写固定权重或改变追加次序')
        if lines[record['dictionary_line'] - 1] != text + '\t' + code:
            raise ValueError('十九词字音或空权重格式不一致')
        row = by_line[record['dictionary_line']]
        if (row['output_text'], row['code'], row['selected_weight'], row['source_lines'], row['change_ids']) != (text, code, '', record['source_id'], record['source_id']):
            raise ValueError('十九词来源映射不一致')
        if frequencies.get(text) != record['base_frequency']:
            raise ValueError('十九词基础词频不一致')
        origin = record['original_essay']
        if original[origin['line'] - 1] != origin['raw'] or origin['raw'].split('\t')[0] != text:
            raise ValueError('十九词原始词形来源不一致')
        evidence = record['reading_evidence']
        if evidence['text'] != text or normalize_pinyin(evidence['pinyin']) != code:
            raise ValueError('整词拼音与辞典记录不一致')
        for key in ['search_url', 'entry_url']:
            parsed = urlparse(evidence[key])
            if parsed.scheme != 'https' or parsed.netloc != 'dict.revised.moe.edu.tw':
                raise ValueError('整词读音来源地址不正确')
        if not re.fullmatch('[0-9a-f]{64}', evidence['page_sha256']):
            raise ValueError('整词读音检索快照缺少有效指纹')
    keys = [tuple(line.split('\t')[:2]) for line in lines[lines.index('...') + 1:] if line and not line.startswith('#')]
    if len(keys) != len(set(keys)):
        raise ValueError('十九词修订产生重复字音')
    return {'official_word_readings': len(records), 'base_frequencies_changed': 0}
