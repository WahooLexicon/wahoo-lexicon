#!/usr/bin/env python3
"""Build the simplified 8105-character table from pinned Ice records and kTGH membership."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path('candidates/wahoo_ice_8105')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def membership(text):
    result = {}
    for line in text.splitlines():
        if not line or line.startswith('#'):
            continue
        cp, prop, value = line.split('\t')
        if prop != 'kTGH' or not re.fullmatch(r'2013:[1-9][0-9]{0,3}', value):
            raise ValueError('Invalid standard membership record')
        char = chr(int(cp.removeprefix('U+'), 16))
        if char in result:
            raise ValueError('Duplicate standard character')
        result[char] = int(value.split(':')[1])
    if len(result) != 8105 or set(result.values()) != set(range(1, 8106)):
        raise ValueError('Standard membership must contain all 8105 unique indices')
    return result


def select(ice_text, phrase_text, indices, supplement):
    lines = ice_text.splitlines()
    delimiter = lines.index('...')
    selected = []
    for number, line in enumerate(lines, 1):
        if number <= delimiter+1 or not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) not in (2, 3) or len(parts[0]) != 1:
            raise ValueError('Invalid character dictionary row')
        if parts[0] in indices:
            selected.append((number, line, 'cn_dicts/8105.dict.yaml', 'unchanged_ice_record'))
    covered = {line.split('\t')[0] for _, line, _, _ in selected}
    expected = supplement['expected_text']
    if set(indices)-covered != {expected}:
        raise ValueError('Unexpected missing standard character set')
    original = phrase_text.splitlines()[supplement['source_line']-1]
    fields = original.split('\t')
    if fields != [expected, supplement['expected_code']] or supplement['expected_weight'] != '':
        raise ValueError('Supplement source record changed')
    selected.append((supplement['source_line'], original, 'custom_phrase.txt', 'custom_phrase_to_script_dictionary'))
    pairs = set()
    for _, line, _, _ in selected:
        fields = line.split('\t')
        pair = tuple(fields[:2])
        if pair in pairs or not re.fullmatch('[a-z]+', fields[1]):
            raise ValueError('Duplicate or malformed character reading')
        if len(fields) == 3 and not re.fullmatch('[0-9]+', fields[2]):
            raise ValueError('Invalid source weight')
        pairs.add(pair)
    if {text for text, code in pairs} != set(indices):
        raise ValueError('Incomplete or extra standard character output')
    return selected


def render(root=ROOT):
    lock = json.loads((root/'sources-8105.lock.json').read_text(encoding='utf-8'))
    if lock['baseline'] != 'simplified' or lock['source'] != 'ice':
        raise ValueError('Standard table belongs to Ice simplified baseline')
    for name, digest in lock['files'].items():
        if sha(root/name) != digest:
            raise ValueError('Pinned input changed: '+name)
    indices = membership((root/lock['membership']['file']).read_text(encoding='utf-8'))
    records = select((root/lock['pronunciations']['file']).read_text(encoding='utf-8'),
                     (root/lock['supplement']['file']).read_text(encoding='utf-8'), indices, lock['supplement'])
    header = ['# Wahoo Lexicon: simplified standard-character table.',
              '# Pronunciations/weights: pinned Rime Ice; membership: Unicode kTGH.',
              '# See NOTICE.md, sources-8105.lock.json and provenance.tsv.',
              '---', 'name: wahoo_ice_8105', 'version: "'+lock['version']+'"',
              'sort: by_weight', 'use_preset_vocabulary: false', '...']
    dictionary = '\n'.join(header+[line for _, line, _, _ in records])+'\n'
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
    writer.writerow(['output_line','text','code','weight','standard_index','standard_level',
                     'source_commit','source_path','source_line','operation'])
    for out_line, (source_line, line, source_path, operation) in enumerate(records, len(header)+1):
        fields = line.split('\t'); char, code = fields[:2]; weight = fields[2] if len(fields)==3 else ''
        index = indices[char]; level = 1 if index <= 3500 else 2 if index <= 6500 else 3
        writer.writerow([out_line,char,code,weight,index,level,lock['pronunciations']['commit'],source_path,source_line,operation])
    notice = '''# Wahoo 简体规范单字表

按Unicode 17.0.0 Unihan kTGH（2013年通用规范汉字表序号）限定8105个汉字。kTGH仅用于字表成员和序号，不提供拼音或词频；其数据沿用Unicode License V3。

字音和权重来自固定版本雾凇cn_dicts/8105.dict.yaml，逐条保留原字段、顺序和多音记录；表外字不收入此包。呣m来自同提交custom_phrase.txt第27行，原始权重字段为空，转入普通词典时仍为空。此迁移不继承custom_phrase翻译器的置顶优先级，不声称运行排序与上游短语方案相同。

词典数据沿用雾凇GPL-3.0-only声明，随附LICENSE。上游拼音及字频出处见原始文件头，完整保存于upstream_8105_header.txt及upstream_custom_phrase_header.txt；不以本项目许可替换第三方声明。Unicode映射单独随附UNICODE-LICENSE。未借用朙月字音、权重或繁简转换。

provenance.tsv记录输出行、字音权重、规范序号和层级、雾凇原文件及行号。sources-8105.lock.json固定输入。此包证明标准字集覆盖，不表示全部多音读法、轻声或排序体验已逐一审校。
'''
    ice_lines=(root/lock['pronunciations']['file']).read_text(encoding='utf-8').splitlines()
    phrase_lines=(root/lock['supplement']['file']).read_text(encoding='utf-8').splitlines()
    outputs = {'wahoo_ice_8105.dict.yaml':dictionary.encode('utf-8'),
               'provenance.tsv':stream.getvalue().encode('utf-8'),
               'NOTICE.md':notice.encode('utf-8'),
               'LICENSE':(root/'data/upstream/rime-ice-chars/LICENSE').read_bytes(),
               'UNICODE-LICENSE':(root/'data/upstream/unicode-17.0.0/LICENSE').read_bytes(),
               'upstream_8105_header.txt':('\n'.join(ice_lines[:ice_lines.index('...')+1])+'\n').encode('utf-8'),
               'upstream_custom_phrase_header.txt':('\n'.join(phrase_lines[:24])+'\n').encode('utf-8')}
    manifest={'version':lock['version'],'baseline':'simplified','source':'ice','source_lock':'sources-8105.lock.json',
              'source_lock_sha256':sha(root/'sources-8105.lock.json'),
              'files':{name:hashlib.sha256(data).hexdigest() for name,data in outputs.items()}}
    outputs['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    return outputs


def build(root=ROOT, check=False):
    outputs=render(root); folder=root/OUTPUT
    if check:
        for name,data in outputs.items():
            if not (folder/name).is_file() or (folder/name).read_bytes()!=data:
                raise ValueError('Generated character package differs: '+name)
        if {p.name for p in folder.iterdir()} != set(outputs):
            raise ValueError('Unexpected generated package files')
    else:
        folder.mkdir(parents=True,exist_ok=True)
        for name,data in outputs.items(): (folder/name).write_bytes(data)
    return outputs


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    build(check=args.check); print('Simplified standard-character package verified.' if args.check else 'Simplified standard-character package generated.')
