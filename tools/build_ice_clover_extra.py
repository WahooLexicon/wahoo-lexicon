#!/usr/bin/env python3
"""Third Ice-only batch: Ice intersect Clover defaults, excluding both prior batches."""
import argparse
from collections import Counter
from importlib.metadata import version
import hashlib
import io
import json
import zipfile
from pathlib import Path
import shutil
import tempfile
import urllib.request

from analyze_candidates import add_code, codes, digest, normalize_code, rows
from build_ice_common import baseline_relation, key, publish

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'wahoo_ice_clover_extra'


def extract(ice_files, clover_files, prior_files, baseline_file, converter, output):
    membership, excluded, baseline, exact = set(), set(), {}, set()
    input_counts = {}
    base_membership = set()
    for label, path, scope in clover_files:
        n = 0
        for _, text, _, _ in rows(path):
            normalized = key(text, converter)
            membership.add(normalized)
            if scope == "base_phrase":
                base_membership.add(normalized)
            n += 1
        input_counts['clover/' + label] = n
    for prior_file in prior_files:
        for _, text, _, _ in rows(prior_file):
            excluded.add(key(text, converter))
    for _, text, code, _ in rows(baseline_file):
        add_code(baseline, key(text, converter), normalize_code(code))
        exact.add((text, code))
    selected, shared, raw_texts, raw_pairs = {}, set(), set(), set()
    relations, file_counts, scope_counts = Counter(), Counter(), Counter()
    count = skipped = 0
    output.mkdir(parents=True, exist_ok=True)
    with (output/(PACKAGE+'.dict.yaml')).open('w', encoding='utf-8', newline='\n') as dictionary, (output/(PACKAGE+'.provenance.tsv')).open('w', encoding='utf-8', newline='\n') as provenance:
        dictionary.write('# Wahoo Lexicon: third Ice-only candidate batch.\n'
                         '# SPDX-License-Identifier: GPL-3.0-only\n'
                         '# Source: iDvel/rime-ice; see NOTICE.md and manifest.json.\n'
                         '# Modified 2026-12-13: select Ice rows and exclude both prior-batch keys; row values preserved.\n'
                         f'---\nname: {PACKAGE}\nversion: "2026-12-13"\nsort: by_weight\n'
                         'use_preset_vocabulary: false\ncolumns:\n  - text\n  - code\n  - weight\n...\n')
        provenance.write('record\tsource_path\tsource_line\ttext\tcode\tweight\tcomparison_key\tbaseline_relation\tcomparison_scope\n')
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
                scope = "base_phrase" if normalized in base_membership else "additional_default_only"
                scope_counts[scope] += 1
                relations[relation] += 1
                file_counts[label] += 1
                raw_texts.add(text)
                raw_pairs.add((text, code))
                add_code(selected, normalized, normalize_code(code))
                dictionary.write('\t'.join([text, code] + ([weight] if weight else []))+'\n')
                provenance.write('\t'.join(map(str, [count, label, line, text, code, weight, normalized, relation, scope]))+'\n')
            input_counts['ice/'+label] = n
            print(f'{label}: selected {file_counts[label]:,} / {n:,}', flush=True)
    if set(selected) & excluded:
        raise ValueError('Third batch overlaps prior batches')
    readings = Counter({'same_code_sets': 0, 'overlapping_but_different_code_sets': 0, 'disjoint_code_sets': 0})
    for text, value in selected.items():
        if text not in baseline:
            continue
        a, b = codes(value), codes(baseline[text])
        readings['same_code_sets' if a == b else 'overlapping_but_different_code_sets' if a & b else 'disjoint_code_sets'] += 1
    return {
        'scanned_rows_by_source_file': input_counts,
        'full_ice_clover_intersection_keys': len(shared),
        'intersection_keys_already_in_prior_batches': len(shared & excluded),
        'intersection_rows_skipped_for_prior_batches': skipped,
        'selected_rows': count,
        'selected_rows_by_comparison_scope': dict(scope_counts),
        'selected_keys_by_comparison_scope': {'base_phrase': len(set(selected) & base_membership), 'additional_default_only': len(set(selected) - base_membership)},
        'selected_rows_by_file': dict(file_counts),
        'selected_comparison_keys': len(selected),
        'selected_raw_unique_texts': len(raw_texts),
        'selected_raw_text_code_pairs': len(raw_pairs),
        'duplicate_selected_text_code_rows': count-len(raw_pairs),
        'prior_batches_overlap_keys': len(set(selected) & excluded),
        'row_partition_against_luna': dict(relations),
        'existing_text_keys_against_luna': len(set(selected) & set(baseline)),
        'new_text_keys_against_luna_and_prior_batches': len(set(selected)-set(baseline)),
        'existing_text_key_reading_comparison': dict(readings),
        'three_batches_union_keys': len(set(selected) | excluded),
        'hypothetical_three_batches_plus_luna_union_keys': len(set(selected) | excluded | set(baseline)),
    }


def checked_bytes(data, expected, label):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Checksum mismatch: '+label)
    return data


def archive_inputs(data, lock):
    """Read only named members; never extract archive paths onto disk."""
    archive = lock['comparison_archive']
    checked_bytes(data, archive['sha256'], 'Clover release archive')
    with zipfile.ZipFile(io.BytesIO(data)) as bundle:
        items = [x for x in lock['files'] if x['source']=='clover']
        names = [archive['entry_path']] + [x['path'] for x in items]
        if any(bundle.namelist().count(name) != 1 for name in names):
            raise ValueError('Missing or duplicate expected archive member')
        entry = checked_bytes(bundle.read(archive['entry_path']), archive['entry_sha256'], 'Clover default entry')
        # The pinned entry contains only simple import_tables list items.
        imports = [line.strip()[2:]+'.dict.yaml' for line in entry.decode('utf-8-sig').splitlines() if line.strip().startswith('- ')]
        if sorted(imports) != sorted(x['path'] for x in items):
            raise ValueError('Clover default imports differ from locked scope')
        return {x['cache_path']: checked_bytes(bundle.read(x['path']), x['sha256'], x['path']) for x in items}


def download(url):
    request = urllib.request.Request(url, headers={'User-Agent':'WahooLexicon-build'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def prepare_inputs(cache, lock, fetch):
    missing = []
    for item in lock['files']:
        path = cache/item['cache_path']
        if path.exists():
            if digest(path) != item['sha256']:
                raise ValueError('Altered cached input: '+str(path))
        else:
            missing.append(item)
    if missing and not fetch:
        raise ValueError('Missing input: '+missing[0]['cache_path']+'; use --fetch')
    clover = {}
    if any(x['source']=='clover' for x in missing):
        clover = archive_inputs(download(lock['comparison_archive']['url']), lock)
    for item in missing:
        data = clover[item['cache_path']] if item['source']=='clover' else download(item['url'])
        checked_bytes(data, item['sha256'], item['cache_path'])
        path = cache/item['cache_path']
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)


def run(cache, destination, check, fetch=False):
    import opencc
    if version('OpenCC') != '1.4.2':
        raise ValueError('Install requirements-analysis.txt: OpenCC 1.4.2 is required')
    lock_path = ROOT/'analysis/ice-clover.lock.json'
    lock = json.loads(lock_path.read_text('utf-8'))
    prepare_inputs(cache, lock, fetch)
    prior = [ROOT/x['file'] for x in lock['exclude_packages']]
    for path, item in zip(prior, lock['exclude_packages']):
        if digest(path) != item['sha256']:
            raise ValueError('Prior batch changed; review exclusion lock before rebuilding: '+str(path))
    baseline_lock = json.loads((ROOT/'sources.lock.json').read_text('utf-8'))
    baseline_source = next(x for x in baseline_lock['sources'] if x['id']=='luna-pinyin')
    if digest(ROOT/baseline_source['file']) != baseline_source['sha256']:
        raise ValueError('Baseline input changed')
    with tempfile.TemporaryDirectory(prefix='wahoo-ice-clover-') as temp:
        stage = Path(temp)
        stats = extract(
            [(x['path'], cache/x['cache_path']) for x in lock['files'] if x['source']=='ice'],
            [(x['path'], cache/x['cache_path'], x['scope']) for x in lock['files'] if x['source']=='clover'],
            prior, ROOT/baseline_source['file'], opencc.OpenCC('t2s'), stage)
        for item in lock['files']:
            if stats['scanned_rows_by_source_file'][item['source']+'/'+item['path']] != item['expected_records']:
                raise ValueError('Pinned input count changed')
        if stats['full_ice_clover_intersection_keys'] != 459048 or stats['selected_comparison_keys'] != 99217 or stats['selected_rows'] != 99332:
            raise ValueError('Selection differs from approved third-batch scope')
        for item in lock['files']:
            if item['source']=='ice':
                source = (cache/item['cache_path']).read_text('utf-8-sig')
                header = source.split('\n...\n', 1)[0]+'\n...\n'
                (stage/('upstream_'+Path(item['path']).stem+'_header.txt')).write_text(header, encoding='utf-8', newline='\n')
        shutil.copyfile(ROOT/'licenses/GPL-3.0.txt', stage/'LICENSE')
        notice = """# Wahoo Ice Clover Extra 来源说明

这是第三批独立候选成果，尚未合入正式dist或接入万豪输入法。

词条、原始字形、拼音和权重唯一来源为iDvel/rime-ice固定版本的base/ext。筛选规则：保留NFC＋OpenCC 1.4.2 t2s文本键存在于四叶草1.1.4全部默认导入词典中的雾凇记录，再排除前两批wahoo_ice_common与wahoo_ice_frost_extra已有的全部文本键。排除覆盖该键所有读音和原始形式；剩余雾凇记录按原顺序保留，不根据四叶草读音或权重改写、删除。

四叶草仅提供文本存在性筛选条件，包括clover.base、clover.phrase、默认THUOCL系列及sogou_new_words。四叶草读音不可解析的文本仍参与比较，不将其读音或权重加入本包。逐条来源表的comparison_scope标记base_phrase或additional_default_only；同时出现在两组的键标记为base_phrase。该字段仅说明筛选范围，全部词典数据来源仍为雾凇。

来源版本、输入角色、发布归档及其默认入口哈希、前两批排除文件哈希和构建材料见manifest.json及analysis/ice-clover.lock.json。逐条雾凇文件路径、行号和原始字段见wahoo_ice_clover_extra.provenance.tsv。

本候选数据沿用雾凇GPL-3.0-only声明，随附LICENSE全文及完整上游词典头部，原著作权归上游作者；本项目新增筛选、字典头和追溯说明。项目根LGPL声明不替代本包数据许可。第三方来源和最终发行方式仍在发布前审核范围中。

与朙月重合或读音不一致的内容仅在来源表标注，不覆盖朙月原词、读音或权重。权重保留雾凇原值，尚未完成简繁、排序和输入效果验收。use_preset_vocabulary为false，本包不是完整输入方案。

在仓库根目录安装requirements-analysis.txt后运行python tools/build_ice_clover_extra.py --fetch。前两批词典需与锁定哈希一致。--check在临时目录重建并比较所有产物；分析统计仅写入本地reports/，不提交或上传GitHub。
"""
        (stage/'NOTICE.md').write_text(notice, encoding='utf-8', newline='\n')
        manifest = {
            'package': PACKAGE, 'batch': 3, 'date': '2026-12-13',
            'status': 'candidate_not_approved_for_production',
            'dictionary_data_sources': ['iDvel/rime-ice'],
            'comparison_only_sources': ['fkxxyz/rime-cloverpinyin'],
            'selection': 'Ice rows whose NFC+t2s keys occur in the union of the pinned Clover default dictionaries, excluding all keys in both prior batches. Output fields come from Ice only.',
            'opencc_version': version('OpenCC'), 'opencc_config': 't2s',
            'inputs': lock['files'], 'exclude_packages': lock['exclude_packages'],
            'comparison_archive': lock['comparison_archive'],
            'baseline_input': baseline_source,
            'lock_sha256': digest(lock_path),
            'tools': {name: digest(ROOT/name) for name in ['tools/build_ice_clover_extra.py', 'tools/build_ice_common.py', 'tools/analyze_candidates.py']},
            'artifacts': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in sorted(stage.iterdir())},
        }
        (stage/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
        publish(stage, destination, check)
    if not check:
        report = ROOT/'reports/ice-clover-extra-build-2026-12-13.json'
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
