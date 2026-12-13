#!/usr/bin/env python3
"""Second Ice-only batch: Ice intersect Frost, excluding first-batch text keys."""
import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

from analyze_candidates import add_code, codes, digest, normalize_code, rows
from build_ice_common import baseline_relation, key, publish

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'wahoo_ice_frost_extra'


def extract(ice_files, frost_files, first_file, baseline_file, converter, output):
    membership, excluded, baseline, exact = set(), set(), {}, set()
    input_counts = {}
    for label, path in frost_files:
        n = 0
        for _, text, _, _ in rows(path):
            membership.add(key(text, converter))
            n += 1
        input_counts['frost/' + label] = n
    for _, text, _, _ in rows(first_file):
        excluded.add(key(text, converter))
    for _, text, code, _ in rows(baseline_file):
        add_code(baseline, key(text, converter), normalize_code(code))
        exact.add((text, code))
    selected, shared, raw_texts, raw_pairs = {}, set(), set(), set()
    relations, file_counts = Counter(), Counter()
    count = skipped = 0
    output.mkdir(parents=True, exist_ok=True)
    with (output/(PACKAGE+'.dict.yaml')).open('w', encoding='utf-8', newline='\n') as dictionary, (output/(PACKAGE+'.provenance.tsv')).open('w', encoding='utf-8', newline='\n') as provenance:
        dictionary.write('# Wahoo Lexicon: second Ice-only candidate batch.\n'
                         '# SPDX-License-Identifier: GPL-3.0-only\n'
                         '# Source: iDvel/rime-ice; see NOTICE.md and manifest.json.\n'
                         '# Modified 2026-12-13: select Ice rows and exclude first-batch keys; row values preserved.\n'
                         f'---\nname: {PACKAGE}\nversion: "2026-12-13"\nsort: by_weight\n'
                         'use_preset_vocabulary: false\ncolumns:\n  - text\n  - code\n  - weight\n...\n')
        provenance.write('record\tsource_path\tsource_line\ttext\tcode\tweight\tcomparison_key\tbaseline_relation\n')
        for label, path in ice_files:
            n = 0
            for line, text, code, weight in rows(path):
                n += 1
                normalized = key(text, converter)
                if normalized not in membership:
                    continue
                shared.add(normalized)
                if normalized in excluded:
                    skipped += 1
                    continue
                count += 1
                relation = baseline_relation(text, code, normalized, baseline, exact)
                relations[relation] += 1
                file_counts[label] += 1
                raw_texts.add(text)
                raw_pairs.add((text, code))
                add_code(selected, normalized, normalize_code(code))
                dictionary.write('\t'.join([text, code] + ([weight] if weight else []))+'\n')
                provenance.write('\t'.join(map(str, [count, label, line, text, code, weight, normalized, relation]))+'\n')
            input_counts['ice/'+label] = n
            print(f'{label}: selected {file_counts[label]:,} / {n:,}', flush=True)
    if set(selected) & excluded:
        raise ValueError('Second batch overlaps first batch')
    readings = Counter({'same_code_sets': 0, 'overlapping_but_different_code_sets': 0, 'disjoint_code_sets': 0})
    for text, value in selected.items():
        if text not in baseline:
            continue
        a, b = codes(value), codes(baseline[text])
        readings['same_code_sets' if a == b else 'overlapping_but_different_code_sets' if a & b else 'disjoint_code_sets'] += 1
    return {
        'scanned_rows_by_source_file': input_counts,
        'full_ice_frost_intersection_keys': len(shared),
        'intersection_keys_already_in_first_batch': len(shared & excluded),
        'intersection_rows_skipped_for_first_batch': skipped,
        'selected_rows': count,
        'selected_rows_by_file': dict(file_counts),
        'selected_comparison_keys': len(selected),
        'selected_raw_unique_texts': len(raw_texts),
        'selected_raw_text_code_pairs': len(raw_pairs),
        'duplicate_selected_text_code_rows': count-len(raw_pairs),
        'first_batch_overlap_keys': len(set(selected) & excluded),
        'row_partition_against_luna': dict(relations),
        'existing_text_keys_against_luna': len(set(selected) & set(baseline)),
        'new_text_keys_against_luna_and_first_batch': len(set(selected)-set(baseline)),
        'existing_text_key_reading_comparison': dict(readings),
        'two_batches_union_keys': len(set(selected) | excluded),
        'hypothetical_two_batches_plus_luna_union_keys': len(set(selected) | excluded | set(baseline)),
    }


def run(cache, destination, check, fetch=False):
    import opencc
    if version('OpenCC') != '1.4.2':
        raise ValueError('Install requirements-analysis.txt: OpenCC 1.4.2 is required')
    lock_path = ROOT/'analysis/ice-frost.lock.json'
    lock = json.loads(lock_path.read_text('utf-8'))
    for item in lock['files']:
        path = cache/item['cache_path']
        if not path.exists() and fetch:
            path.parent.mkdir(parents=True, exist_ok=True)
            request = urllib.request.Request(item['url'], headers={'User-Agent': 'WahooLexicon-build'})
            with urllib.request.urlopen(request, timeout=120) as response:
                data = response.read()
            import hashlib
            if hashlib.sha256(data).hexdigest() != item['sha256']:
                raise ValueError('Downloaded checksum mismatch: '+item['cache_path'])
            path.write_bytes(data)
        if not path.exists() or digest(path) != item['sha256']:
            raise ValueError('Missing or altered input: '+str(path))
    first = ROOT/lock['exclude_package']['file']
    if digest(first) != lock['exclude_package']['sha256']:
        raise ValueError('First batch changed; explicitly review the exclusion lock before rebuilding')
    baseline_lock = json.loads((ROOT/'sources.lock.json').read_text('utf-8'))
    baseline_source = next(x for x in baseline_lock['sources'] if x['id']=='luna-pinyin')
    if digest(ROOT/baseline_source['file']) != baseline_source['sha256']:
        raise ValueError('Baseline input changed')
    with tempfile.TemporaryDirectory(prefix='wahoo-ice-frost-') as temp:
        stage = Path(temp)
        stats = extract(
            [(x['path'], cache/x['cache_path']) for x in lock['files'] if x['source']=='ice'],
            [(x['path'], cache/x['cache_path']) for x in lock['files'] if x['source']=='frost'],
            first, ROOT/baseline_source['file'], opencc.OpenCC('t2s'), stage)
        for item in lock['files']:
            if stats['scanned_rows_by_source_file'][item['source']+'/'+item['path']] != item['expected_records']:
                raise ValueError('Pinned input count changed')
        if stats['full_ice_frost_intersection_keys'] != 563431 or stats['selected_comparison_keys'] != 170298:
            raise ValueError('Selection differs from approved second-batch scope')
        for item in lock['files']:
            if item['source']=='ice':
                source = (cache/item['cache_path']).read_text('utf-8-sig')
                header = source.split('\n...\n', 1)[0]+'\n...\n'
                (stage/('upstream_'+Path(item['path']).stem+'_header.txt')).write_text(header, encoding='utf-8', newline='\n')
        shutil.copyfile(ROOT/'licenses/GPL-3.0.txt', stage/'LICENSE')
        notice = '''# Wahoo Ice Frost Extra 来源说明

这是第二批独立候选成果，尚未合入正式dist或接入万豪输入法。

词条、原始字形、拼音和权重唯一来源为iDvel/rime-ice固定版本的base/ext。筛选规则：保留NFC＋OpenCC t2s文本键存在于白霜base/ext中的雾凇记录，再排除第一批wahoo_ice_common已有的全部文本键。排除按文本键执行，不仅仅去除相同的词语／读音组合。剩余雾凇多读音及原始形式全部保留，不根据白霜读音或权重改写。

白霜只提供文本存在性筛选条件；第一批候选只提供排除条件。两者均不向本词典或逐条来源表提供词形、拼音或权重。来源版本、输入角色、第一批排除文件哈希和构建材料见manifest.json及analysis/ice-frost.lock.json。逐条来源见wahoo_ice_frost_extra.provenance.tsv。

本候选数据沿用雾凇GPL-3.0-only声明，随附LICENSE全文及完整上游词典头部，原著作权归上游作者；本项目新增筛选、字典头和追溯说明。项目根LGPL声明不替代本包数据许可。第三方来源和最终发行方式仍在发布前审核范围中。

与朙月重合或读音不一致的内容仅在来源表标注，不覆盖朙月原词、读音或权重。权重保留雾凇原值，尚未完成简繁、排序和输入效果验收。use_preset_vocabulary为false，本包不是完整输入方案。

在仓库根目录安装requirements-analysis.txt后运行python tools/build_ice_frost_extra.py --fetch。第一批词典需与锁定哈希一致。--check在临时目录重建并比较所有产物；分析统计仅写入本地reports/，不提交或上传GitHub。
'''
        (stage/'NOTICE.md').write_text(notice, encoding='utf-8', newline='\n')
        manifest = {
            'package': PACKAGE, 'batch': 2, 'date': '2026-12-13',
            'status': 'candidate_not_approved_for_production',
            'dictionary_data_sources': ['iDvel/rime-ice'],
            'comparison_only_sources': ['gaboolic/rime-frost'],
            'selection': 'Ice rows whose NFC+t2s keys occur in Frost, excluding all keys in the pinned first batch. Output fields come from Ice only.',
            'opencc_version': version('OpenCC'), 'opencc_config': 't2s',
            'inputs': lock['files'], 'exclude_package': lock['exclude_package'],
            'baseline_input': baseline_source,
            'lock_sha256': digest(lock_path),
            'tools': {name: digest(ROOT/name) for name in ['tools/build_ice_frost_extra.py', 'tools/build_ice_common.py', 'tools/analyze_candidates.py']},
            'artifacts': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in sorted(stage.iterdir())},
        }
        (stage/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
        publish(stage, destination, check)
    if not check:
        report = ROOT/'reports/ice-frost-extra-build-2026-12-13.json'
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT/'.cache/candidates')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'candidates'/PACKAGE)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    run(args.cache, args.output_dir, args.check, args.fetch)
