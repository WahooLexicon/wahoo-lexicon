"""繁体漏编词的显式整词编码、来源校验及上一阶段快照还原。"""
import csv
import hashlib
import io
import json
import re
import unicodedata
import traditional_shan_reading
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
METADATA = 'metadata/missing-word-readings-20261221.json'
TARGETS = (
    ('阿里', 'a li'),
    ('公里', 'gong li'),
    ('小丑', 'xiao chou'),
    ('批准', 'pi zhun'),
    ('皇后', 'huang hou'),
    ('佣金', 'yong jin'),
    ('游泳', 'you yong'),
    ('征服', 'zheng fu'),
    ('傢伙', 'jia huo'),
    ('划算', 'hua suan'),
    ('若干', 'ruo gan'),
    ('天后', 'tian hou'),
    ('干涉', 'gan she'),
    ('太后', 'tai hou'),
    ('上游', 'shang you'),
    ('下游', 'xia you'),
    ('倒霉', 'dao mei'),
    ('岩石', 'yan shi'),
    ('夸克', 'kua ke'),
    ('千里', 'qian li'),
    ('里程', 'li cheng'),
    ('云云', 'yun yun'),
    ('不划算', 'bu hua suan'),
    ('里程碑', 'li cheng bei'),
    ('平方公里', 'ping fang gong li'),
    ('划船', 'hua chuan'),
    ('北斗', 'bei dou'),
    ('征途', 'zheng tu'),
    ('王后', 'wang hou'),
    ('尼采', 'ni cai'),
    ('游泳池', 'you yong chi'),
    ('香格里拉', 'xiang ge li la'),
    ('中游', 'zhong you'),
    ('游牧民族', 'you mu min zu'),
    ('文采', 'wen cai'),
    ('伙食', 'huo shi'),
    ('肥皂', 'fei zao'),
    ('里昂', 'li ang'),
    ('相干', 'xiang gan'),
    ('茶几', 'cha ji'),
    ('馬德里', 'ma de li'),
    ('岳父', 'yue fu'),
    ('人云亦云', 'ren yun yi yun'),
    ('征程', 'zheng cheng'),
    ('岳母', 'yue mu'),
    ('影后', 'ying hou'),
    ('占卜', 'zhan bu'),
    ('百里', 'bai li'),
    ('故里', 'gu li'),
    ('漏斗', 'lou dou'),
    ('興高采烈', 'xing gao cai lie'),
    ('不知所云', 'bu zhi suo yun'),
    ('游牧', 'you mu'),
    ('香皂', 'xiang zao'),
    ('千里馬', 'qian li ma'),
    ('斯里蘭卡', 'si li lan ka'),
    ('占星', 'zhan xing'),
    ('神采', 'shen cai'),
    ('吉凶', 'ji xiong'),
    ('斗篷', 'dou peng'),
    ('准予', 'zhun yu'),
    ('神采飛揚', 'shen cai fei yang'),
    ('后羿', 'hou yi'),
    ('拮据', 'jie ju'),
    ('里斯本', 'li si ben'),
    ('游水', 'you shui'),
    ('里人', 'li ren'),
    ('泰斗', 'tai dou'),
    ('精采', 'jing cai'),
    ('辟邪', 'bi xie'),
    ('辟邪', 'pi xie'),
    ('八里', 'ba li'),
    ('肥皂劇', 'fei zao ju'),
    ('北里', 'bei li'),
    ('伙食費', 'huo shi fei'),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalize_pinyin(text):
    # ü先转换为v，再移除声调，避免nǚ误变为nu。
    text = unicodedata.normalize('NFD', text.lower()).replace('u\u0308', 'v')
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


def restore_parent(package, name, data):
    data = traditional_shan_reading.restore_parent(package, name, data)
    path = package / METADATA
    if not path.exists():
        return data
    spec = json.loads(path.read_text(encoding='utf-8'))['files'].get(name)
    if spec is None or sha(data) != spec['after_sha256']:
        return data
    suffix = spec['appended'].encode('utf-8')
    if not suffix or not data.endswith(suffix):
        raise ValueError('漏编词追加内容不匹配：' + name)
    parent = data[:-len(suffix)]
    if sha(parent) != spec['before_sha256']:
        raise ValueError('漏编词修订无法还原：' + name)
    return parent


def validate(package):
    revision = json.loads((package / METADATA).read_text(encoding='utf-8'))
    dictionary = 'wahoo_main_traditional.dict.yaml'
    if revision['baseline'] != 'traditional' or set(revision['files']) != {dictionary, 'provenance.tsv'}:
        raise ValueError('漏编词修订文件或基线不正确')
    records = revision['records']
    if len(records) != len(TARGETS) or tuple((r['text'], r['code']) for r in records) != TARGETS:
        raise ValueError('漏编词修订范围不正确')
    current = {name: traditional_shan_reading.restore_parent(package, name, (package / name).read_bytes()) for name in revision['files']}
    for name, spec in revision['files'].items():
        if sha(current[name]) != spec['after_sha256']:
            raise ValueError('漏编词修订当前文件不匹配：' + name)
        restore_parent(package, name, current[name])
    source = revision['essay_source']
    raw = (ROOT / source['path']).read_bytes()
    if sha(raw) != source['sha256']:
        raise ValueError('漏编词原始词频来源不匹配')
    original = raw.decode('utf-8-sig').splitlines()
    essay = (package / 'wahoo_traditional_essay.txt').read_bytes()
    if sha(essay) != revision['unchanged_essay_sha256']:
        raise ValueError('漏编词修订不应修改基础词频')
    frequencies = dict(line.split('\t') for line in essay.decode('utf-8').splitlines())
    parent = restore_parent(package, dictionary, current[dictionary]).decode('utf-8')
    parent_words = {line.split('\t')[0] for line in parent.split('\n...\n', 1)[1].splitlines() if line and not line.startswith('#')}
    lines = current[dictionary].decode('utf-8').splitlines()
    provenance = list(csv.DictReader(io.StringIO(current['provenance.tsv'].decode('utf-8')), delimiter='\t'))
    by_line = {int(row['output_line']): row for row in provenance}
    if revision['files'][dictionary]['appended'] != ''.join(r['text'] + '\t' + r['code'] + '\n' for r in records):
        raise ValueError('漏编词追加范围超出逐条记录')
    for index, record in enumerate(records, 1):
        text, code = record['text'], record['code']
        if text in parent_words or record['weight'] != '' or record['dictionary_line'] != len(parent.splitlines()) + index:
            raise ValueError('漏编词不得覆盖旧词、填写固定权重或改变追加次序')
        if lines[record['dictionary_line'] - 1] != text + '\t' + code:
            raise ValueError('漏编词字音或空权重格式不一致')
        row = by_line[record['dictionary_line']]
        if (row['output_text'], row['code'], row['selected_weight'], row['source_lines'], row['change_ids']) != (text, code, '', record['source_id'], record['source_id']):
            raise ValueError('漏编词来源映射不一致')
        if frequencies.get(text) != record['base_frequency']:
            raise ValueError('漏编词基础词频不一致')
        origin = record['original_essay']
        if original[origin['line'] - 1] != origin['raw'] or origin['raw'].split('\t')[0] != text:
            raise ValueError('漏编词原始词形来源不一致')
        evidence = record['reading_evidence']
        if evidence['text'] != text or normalize_pinyin(evidence['pinyin']) != code:
            raise ValueError('整词拼音与辞典记录不一致')
        for key in ['search_url', 'entry_url']:
            parsed = urlparse(evidence[key])
            if parsed.scheme != 'https' or parsed.netloc != 'dict.revised.moe.edu.tw':
                raise ValueError('整词读音来源地址不正确')
        if not re.fullmatch('[0-9a-f]{64}', evidence['page_sha256']):
            raise ValueError('整词读音检索快照缺少有效指纹')
    for record in records:
        if len(record['text']) < 2 or any(c.isdecimal() for c in record['text']):
            raise ValueError('漏编词不能追加单字或含数字词形')
        if not re.fullmatch(r'[a-z]+(?: [a-z]+)*', record['code']) or len(record['code'].split()) != len(record['text']):
            raise ValueError('漏编词拼音格式或音节数不正确')
    keys = [tuple(line.split('\t')[:2]) for line in lines[lines.index('...') + 1:] if line and not line.startswith('#')]
    if len(keys) != len(set(keys)):
        raise ValueError('漏编词修订产生重复字音')
    return {'missing_word_readings': len(records), 'missing_word_texts': len({r['text'] for r in records}), 'base_frequencies_changed': 0}
