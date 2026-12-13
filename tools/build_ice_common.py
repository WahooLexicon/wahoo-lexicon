#!/usr/bin/env python3
"""Build an Ice-only candidate; Wanxiang contributes only text membership."""
import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import tempfile
import unicodedata

from analyze_candidates import add_code, codes, digest, normalize_code, rows

ROOT = Path(__file__).resolve().parents[1]


def key(text, converter):
    return converter.convert(unicodedata.normalize('NFC', text))


def baseline_relation(text, code, normalized, baseline, exact_pairs):
    if normalized not in baseline:
        return 'new_text_key'
    if (text, code) in exact_pairs:
        return 'exact_text_code_duplicate'
    if normalize_code(code) in codes(baseline[normalized]):
        return 'same_key_code_different_form'
    return 'existing_key_new_code_review'


def extract(ice_files, comparison_files, baseline_file, essay_file, converter, output):
    """Every exported value comes from an Ice row, never comparison data."""
    membership = set()
    input_counts = {}
    for label, path in comparison_files:
        count = 0
        for _, text, _, _ in rows(path):
            membership.add(key(text, converter))
            count += 1
        input_counts[label] = count
    baseline, exact_pairs, essay = {}, set(), set()
    for _, text, code, _ in rows(baseline_file):
        add_code(baseline, key(text, converter), normalize_code(code))
        exact_pairs.add((text, code))
    for line in essay_file.read_text('utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            essay.add(key(line.split('\t')[0], converter))
    selected, raw_texts, pairs = {}, set(), set()
    relations, file_counts = Counter(), Counter()
    output.mkdir(parents=True, exist_ok=True)
    with (output/'wahoo_ice_common.dict.yaml').open('w', encoding='utf-8', newline='\n') as dictionary, (output/'wahoo_ice_common.provenance.tsv').open('w', encoding='utf-8', newline='\n') as provenance:
        dictionary.write('# Wahoo Lexicon: Ice-only intersection candidate; not quality-approved.\n'
                         '# Data source: iDvel/rime-ice. See NOTICE.md and manifest.json.\n'
                         '# SPDX-License-Identifier: GPL-3.0-only\n'
                         '# Modified 2026-12-13: selected rows, new dictionary header; row values preserved.\n'
                         '---\nname: wahoo_ice_common\nversion: "2026-12-13"\nsort: by_weight\n'
                         'use_preset_vocabulary: false\ncolumns:\n  - text\n  - code\n  - weight\n...\n')
        provenance.write('record\tsource_path\tsource_line\ttext\tcode\tweight\tcomparison_key\tbaseline_relation\n')
        count = 0
        for label, path in ice_files:
            scanned = 0
            for line, text, code, weight in rows(path):
                scanned += 1
                normalized = key(text, converter)
                if normalized not in membership:
                    continue
                count += 1
                relation = baseline_relation(text, code, normalized, baseline, exact_pairs)
                relations[relation] += 1
                file_counts[label] += 1
                raw_texts.add(text)
                pairs.add((text, code))
                add_code(selected, normalized, normalize_code(code))
                dictionary.write('\t'.join([text, code] + ([weight] if weight else [])) + '\n')
                provenance.write('\t'.join(map(str, [count, label, line, text, code, weight, normalized, relation])) + '\n')
            input_counts[label] = scanned
            print(f'{label}: selected {file_counts[label]:,} / {scanned:,}', flush=True)
    overlap = Counter({'same_code_sets': 0, 'overlapping_but_different_code_sets': 0, 'disjoint_code_sets': 0})
    for text, value in selected.items():
        if text not in baseline:
            continue
        a, b = codes(value), codes(baseline[text])
        overlap['same_code_sets' if a == b else 'overlapping_but_different_code_sets' if a & b else 'disjoint_code_sets'] += 1
    new_keys = sum(text not in baseline for text in selected)
    return {
        'selected_rows': count,
        'selected_raw_unique_texts': len(raw_texts),
        'selected_raw_text_code_pairs': len(pairs),
        'duplicate_selected_text_code_rows': count-len(pairs),
        'selected_comparison_keys': len(selected),
        'selected_rows_by_file': dict(file_counts),
        'scanned_rows_by_file': input_counts,
        'row_partition_against_luna': dict(relations),
        'new_text_keys_against_luna': new_keys,
        'existing_text_keys_against_luna': len(selected)-new_keys,
        'new_text_keys_absent_from_luna_and_essay': sum(text not in baseline and text not in essay for text in selected),
        'existing_text_key_reading_comparison': dict(overlap),
        'baseline_text_keys': len(baseline),
        'hypothetical_union_text_keys': len(baseline)+new_keys,
    }


def publish(stage, destination, check):
    for file in sorted(stage.iterdir()):
        target = destination/file.name
        if check:
            if not target.is_file() or digest(file) != digest(target):
                raise ValueError('Missing or stale output: '+str(target))
        else:
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, target)


def run(cache, destination, check):
    import opencc
    if version('OpenCC') != '1.4.2':
        raise ValueError('Install requirements-analysis.txt: OpenCC 1.4.2 is required')
    lock = json.loads((ROOT/'analysis/candidates.lock.json').read_text('utf-8'))
    baseline_lock = json.loads((ROOT/'sources.lock.json').read_text('utf-8'))
    for item in lock['files']:
        path = cache/item['cache_path']
        if not path.is_file() or digest(path) != item['sha256']:
            raise ValueError('Missing or changed input: '+str(path)+'; use analyze_candidates.py --fetch to cache pinned inputs')
    for item in baseline_lock['sources']:
        if digest(ROOT/item['file']) != item['sha256']:
            raise ValueError('Changed baseline input: '+item['file'])
    with tempfile.TemporaryDirectory(prefix='wahoo-ice-common-') as temp:
        stage = Path(temp)
        stats = extract(
            [(x['path'], cache/x['cache_path']) for x in lock['files'] if x['source']=='ice'],
            [(x['path'], cache/x['cache_path']) for x in lock['files'] if x['source']=='wanxiang'],
            ROOT/'data/upstream/luna-pinyin/luna_pinyin.dict.yaml',
            ROOT/'data/upstream/essay/essay.txt', opencc.OpenCC('t2s'), stage)
        for item in lock['files']:
            if stats['scanned_rows_by_file'][item['path']] != item['expected_records']:
                raise ValueError('Pinned input count changed')
        if stats['selected_comparison_keys'] != 488279:
            raise ValueError('Intersection differs from approved selection scope')
        for item in lock['files']:
            if item['source'] == 'ice':
                source = (cache/item['cache_path']).read_text('utf-8-sig')
                header = source.split('\n...\n', 1)[0]+'\n...\n'
                (stage/('upstream_'+Path(item['path']).stem+'_header.txt')).write_text(header,encoding='utf-8',newline='\n')
        shutil.copyfile(ROOT/'licenses/GPL-3.0.txt', stage/'LICENSE')
        manifest = {
            'package': 'wahoo_ice_common', 'status': 'local_candidate_not_approved_for_release',
            'date': '2026-12-13', 'dictionary_data_sources': ['iDvel/rime-ice'],
            'comparison_only_sources': ['amzxyz/rime-wanxiang'],
            'selection': 'Include each original Ice row whose NFC+t2s text key occurs in the pinned Wanxiang files. Wanxiang codes and weights are not used, exported or substituted.',
            'opencc_version': version('OpenCC'), 'opencc_config': 't2s',
            'inputs': [{**x, 'role': 'dictionary_data' if x['source']=='ice' else 'text_membership_only'} for x in lock['files']],
            'baseline_inputs': baseline_lock['sources'],
            'builder_sha256': digest(Path(__file__)),
            'parser_sha256': digest(ROOT/'tools/analyze_candidates.py'),
            'candidate_lock_sha256': digest(ROOT/'analysis/candidates.lock.json'),
            'artifacts': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in sorted(stage.iterdir())},
        }
        (stage/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8',newline='\n')
        notice = '''# Wahoo Ice Common 来源说明

这是独立的本地候选包，尚未合入正式词库或接入万豪输入法。

词条、拼音和权重唯一提取来源：iDvel/rime-ice 的 base/ext，固定提交及SHA-256见manifest.json。保留原始文本、读音和权重值，按base、ext原顺序筛选；词典入口及说明由Wahoo Lexicon新增。每条输出对应的源文件和行号见wahoo_ice_common.provenance.tsv。

雾凇声明GPL-3.0-only，本候选数据沿用该声明，随附LICENSE全文。上游著作权归其作者；完整原词典头部保存在upstream_*_header.txt，包含组成来源、致谢及修订说明。本项目根LGPL声明不替代本候选数据的适用许可。第三方组成来源和最终发行方式仍待发布前审核。

万象仅用于文本存在性筛选，不向词典或逐条来源表提供词形、拼音或权重。manifest.json保留比较输入的仓库、固定版本及其许可线索，以便复现实验；这不表示万象成为词典记录来源。

仅完成格式及来源校验，未审核所有读音、简繁对应或输入体验。原始权重没有与朙月权重校准；use_preset_vocabulary设为false以避免隐式带入essay，该配置不意味着本包是完整输入方案。不要用本包替换现有字表或直接覆盖正式核心词库。

复现：在仓库根目录安装requirements-analysis.txt，缓存analysis/candidates.lock.json所列文件，再运行python tools/build_ice_common.py。使用--check在临时目录重建并逐文件比较。原始数据下载地址和校验值均在manifest.json中。
'''
        (stage/'NOTICE.md').write_text(notice,encoding='utf-8',newline='\n')
        publish(stage, destination, check)
    if not check:
        report_path = ROOT/'reports/ice-common-build-2026-12-13.json'
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT/'.cache/candidates')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'candidates/wahoo_ice_common')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    run(args.cache, args.output_dir, args.check)
