#!/usr/bin/env python3
"""Analyze pinned candidate vocabularies; never changes distributable dictionaries."""
import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import unicodedata
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_LIMIT = 30


def normalize_code(code):
    # Preserve diaeresis before dropping tone marks: lǜ -> lv, not lu.
    tokens = []
    for token in code.lower().strip().split():
        chars = unicodedata.normalize('NFD', token.replace('u:', 'ü'))
        chars = chars.replace('u\u0308', 'v')
        plain = ''.join(c for c in chars if not unicodedata.combining(c))
        if not re.fullmatch('[a-z]+', plain):
            raise ValueError('Unsupported pinyin token: ' + token)
        tokens.append(plain)
    if not tokens:
        raise ValueError('Empty pinyin')
    return ' '.join(tokens)


def rows(path):
    in_body = False
    with path.open(encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            line = line.rstrip('\r\n')
            if not in_body:
                in_body = line.strip() == '...'
                continue
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            fields = line.split('\t')
            if len(fields) not in (2, 3):
                raise ValueError(f'{path.name}:{number}: unexpected columns')
            text, code = fields[:2]
            if text != text.strip() or not text:
                raise ValueError(f'{path.name}:{number}: invalid text')
            weight = fields[2].split('#', 1)[0].strip() if len(fields) == 3 else ''
            yield number, text, code.strip(), weight
    if not in_body:
        raise ValueError('Missing dictionary header terminator: ' + str(path))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def codes(value):
    return {value} if isinstance(value, str) else value


def add_code(mapping, text, code):
    old = mapping.get(text)
    if old is None:
        mapping[text] = code
    elif isinstance(old, str):
        if old != code:
            mapping[text] = {old, code}
    else:
        old.add(code)


def han_only(word):
    return all(c == '〇' or unicodedata.name(c, '').startswith('CJK UNIFIED IDEOGRAPH')
               or unicodedata.name(c, '').startswith('CJK COMPATIBILITY IDEOGRAPH') for c in word)


def analyze_source(name, paths, converters):
    simplify, traditional, taiwan, hongkong = converters
    mapping, first_raw = {}, {}
    raw_texts, supported_raw_texts = set(), set()
    hist, flags = Counter(), Counter()
    samples = {key: [] for key in ['invalid_code', 'invalid_weight', 'simplification_collision', 'code_count_mismatch',
                                   'roundtrip_changed', 'regional_output_difference', 'non_han']}
    file_stats = []
    raw_pairs = set()
    for path in paths:
        count = 0
        for line, raw, original_code, weight in rows(path):
            count += 1
            raw_texts.add(raw)
            raw_pairs.add((raw, original_code))
            if weight and not re.fullmatch(r'\d+(?:\.\d+)?%?', weight):
                flags['invalid_weight_rows'] += 1
                if len(samples['invalid_weight']) < SAMPLE_LIMIT:
                    samples['invalid_weight'].append({'text':raw,'weight':weight,'file':path.name,'line':line})
            elif weight:
                flags['rows_with_percentage_weight' if weight.endswith('%') else 'rows_with_numeric_weight'] += 1
                if weight.rstrip('%') == '0': flags['rows_with_zero_weight'] += 1
            else:
                flags['rows_without_weight'] += 1
            try:
                code = normalize_code(original_code)
            except ValueError:
                flags['invalid_code_rows'] += 1
                if len(samples['invalid_code']) < SAMPLE_LIMIT:
                    samples['invalid_code'].append({'text':raw,'code':original_code,'file':path.name,'line':line})
                continue
            supported_raw_texts.add(raw)
            text = simplify.convert(unicodedata.normalize('NFC', raw))
            if raw != text: flags['rows_changed_by_simplification'] += 1
            previous = first_raw.setdefault(text, raw)
            if previous != raw and len(samples['simplification_collision']) < SAMPLE_LIMIT:
                samples['simplification_collision'].append({'normalized':text,'forms':[previous,raw]})
            if len(code.split()) != len(text):
                flags['code_count_mismatch_rows'] += 1
                if len(samples['code_count_mismatch']) < SAMPLE_LIMIT:
                    samples['code_count_mismatch'].append({'text':text,'code':code})
            add_code(mapping, text, code)
        file_stats.append({'file':path.name,'records':count})
        print(f'{name}: read {path.name}: {count:,}', flush=True)
    del first_raw
    for text in mapping:
        length=len(text)
        hist[str(length) if length <= 12 else '13+'] += 1
        if length == 1: flags['single_character_texts'] += 1
        if not han_only(text):
            flags['non_han_texts'] += 1
            if len(samples['non_han']) < SAMPLE_LIMIT: samples['non_han'].append(text)
        trad=traditional.convert(text)
        back=simplify.convert(trad)
        if back != text:
            flags['roundtrip_changed_texts'] += 1
            if len(samples['roundtrip_changed']) < SAMPLE_LIMIT:
                samples['roundtrip_changed'].append({'simplified_key':text,'traditional':trad,'back':back})
        tw=taiwan.convert(text); hk=hongkong.convert(text)
        if len({trad,tw,hk}) > 1:
            flags['regional_output_difference_texts'] += 1
            if len(samples['regional_output_difference']) < SAMPLE_LIMIT:
                samples['regional_output_difference'].append({'text':text,'generic':trad,'taiwan':tw,'hongkong':hk})
    pairs=sum(len(codes(v)) for v in mapping.values())
    stats={'files':file_stats,'raw_records':sum(x['records'] for x in file_stats),
           'raw_unique_texts':len(raw_texts),'raw_unique_text_code_pairs':len(raw_pairs),
           'normalized_unique_texts':len(mapping),'normalized_text_code_pairs':pairs,
           'raw_texts_with_no_supported_code':len(raw_texts - supported_raw_texts),
           'collapsed_text_count':len(supported_raw_texts)-len(mapping),
           'texts_with_multiple_untoned_codes':sum(not isinstance(v,str) for v in mapping.values()),
           'length_histogram':dict(sorted(hist.items(),key=lambda p:int(p[0].rstrip('+')))),
           'review_flags':dict(flags),'samples':samples}
    return mapping,stats


def run(cache, output, fetch):
    import opencc
    lock=json.loads((ROOT/'analysis/candidates.lock.json').read_text('utf-8'))
    for item in lock['files']:
        path=cache/item['cache_path']
        if not path.exists() and fetch:
            path.parent.mkdir(parents=True,exist_ok=True)
            request=urllib.request.Request(item['url'],headers={'User-Agent':'WahooLexicon-analysis'})
            with urllib.request.urlopen(request, timeout=120) as response:
                data=response.read()
            if hashlib.sha256(data).hexdigest()!=item['sha256']:
                raise ValueError('Downloaded checksum mismatch: '+item['cache_path'])
            path.write_bytes(data)
        if not path.exists() or digest(path)!=item['sha256']:
            raise ValueError('Missing or altered candidate file: '+item['cache_path'])
    converters=tuple(opencc.OpenCC(c) for c in ['t2s','s2t','s2tw','s2hk'])
    mappings, stats={},{}
    for name in ['ice','wanxiang']:
        paths=[cache/x['cache_path'] for x in lock['files'] if x['source']==name]
        mappings[name],stats[name]=analyze_source(name,paths,converters)
        for file in stats[name]['files']:
            expected=next(x['expected_records'] for x in lock['files'] if x['source']==name and Path(x['path']).name==file['file'])
            if file['records']!=expected: raise ValueError('Record count differs from pinned review')
    a,b=mappings['ice'],mappings['wanxiang']
    shared=0; disjoint=0; differing=0; shared_pairs=0; examples=[]
    for text,ac in a.items():
        if text not in b: continue
        shared+=1; ac=codes(ac);bc=codes(b[text]); shared_pairs+=len(ac & bc)
        if ac!=bc: differing+=1
        if not ac & bc:
            disjoint+=1
            if len(examples)<SAMPLE_LIMIT:examples.append({'text':text,'ice':sorted(ac),'wanxiang':sorted(bc)})
    baseline={}
    for _,raw,code,_ in rows(ROOT/'data/upstream/luna-pinyin/luna_pinyin.dict.yaml'):
        add_code(baseline,converters[0].convert(raw),normalize_code(code))
    essay=set()
    with (ROOT/'data/upstream/essay/essay.txt').open(encoding='utf8') as stream:
        for line in stream:
            if line.strip(): essay.add(converters[0].convert(line.split('\t')[0]))
    for name,mapping in mappings.items():
        against={'absent_from_luna_texts':0,'absent_from_luna_and_essay_texts':0,'matching_luna_text_but_disjoint_codes':0}
        for text,value in mapping.items():
            if text not in baseline:
                against['absent_from_luna_texts']+=1
                if text not in essay: against['absent_from_luna_and_essay_texts']+=1
            elif not codes(value)&codes(baseline[text]):against['matching_luna_text_but_disjoint_codes']+=1
        stats[name]['against_current_baseline']=against
    result={'analysis_date':'2026-12-13','opencc_version':version('OpenCC'),
            'opencc_configs':['t2s','s2t','s2tw','s2hk'],'candidate_lock_sha256':digest(ROOT/'analysis/candidates.lock.json'),
            'baseline_inputs':{p:digest(ROOT/p) for p in ['data/upstream/luna-pinyin/luna_pinyin.dict.yaml','data/upstream/essay/essay.txt']},
            'method':'Full file scan. NFC+t2s creates comparison keys only. Toneless codes preserve ü as v. No lexical equivalence, regional reading correctness or input quality is inferred.',
            'limitations':['Simplification collisions and conversion round trips are review proxies, not exhaustive ambiguity detection.',
                           's2tw/s2hk compare character variants; regional vocabulary preferences are not assessed.',
                           'No automatic quality-based exclusion, weighting or 800k selection has been performed.',
                           'Absent from dictionary/essay does not mean absent from Rime composition capability.',
                           'Inline samples are bounded review examples, not approved vocabulary; source licenses remain applicable.'],
            'sources':stats,'comparison':{'shared_normalized_texts':shared,'ice_only_texts':len(a)-shared,
            'wanxiang_only_texts':len(b)-shared,'union_normalized_texts':len(a)+len(b)-shared,
            'shared_normalized_text_code_pairs':shared_pairs,'shared_texts_with_different_code_sets':differing,
            'shared_texts_with_disjoint_code_sets':disjoint,'disjoint_code_examples':examples}}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps(result['comparison'],ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=ROOT/'.cache/candidates')
    parser.add_argument('--output',type=Path,default=ROOT/'reports/core-candidates-2026-12-13.json')
    parser.add_argument('--fetch',action='store_true',help='Download missing pinned sources into ignored local cache')
    args=parser.parse_args()
    run(args.cache,args.output,args.fetch)
