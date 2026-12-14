#!/usr/bin/env python3
"""Build two versioned release archives from pinned repository inputs only."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

import build_reviewed_trial as trial
import build_ice_8105 as standard_chars

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {'traditional': ['luna'], 'simplified': ['wahoo_ice_8105', 'wahoo_main']}
NAMES = {'luna': 'wahoo_traditional', 'wahoo_ice_8105': 'wahoo_ice_8105', 'wahoo_main': 'wahoo_main'}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def write_json(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=2)+"\n")


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def version_dictionary(text, name, version):
    header, body = text.split('\n...\n', 1)
    header = [line for line in header.splitlines()
              if not line.startswith('# Wahoo local trial:')
              and not line.startswith('# See build-manifest.json')]
    assert sum(line.startswith('name:') for line in header) == 1
    assert sum(line.startswith('version:') for line in header) == 1
    header = [('name: '+name if line.startswith('name:') else
               'version: "'+version+'"' if line.startswith('version:') else line)
              for line in header]
    prefix = ['# Wahoo Lexicon release '+version,
              '# Exact-record changes and sources: ../metadata/; original notices retained.']
    if name == 'wahoo_main':
        # Keep output line numbers identical to the working dictionary.
        header = ['# SPDX-License-Identifier: GPL-3.0-only',
                  '# Rime Ice, with reviewed readings and edited weights.'] + header[4:]
    result = '\n'.join(prefix+header)+'\n...\n'+body
    if len(prefix+header) != len(text.split('\n...\n', 1)[0].splitlines()):
        raise ValueError('Dictionary header changed record line numbers')
    return result


def schema(baseline, version):
    return f'''schema:
  schema_id: wahoo_{baseline}
  name: Wahoo {'繁體' if baseline == 'traditional' else '简体'}
  version: "{version}"
engine:
  processors: [speller, selector, navigator, express_editor]
  segmentors: [abc_segmentor, fallback_segmentor]
  translators: [script_translator]
speller:
  alphabet: abcdefghijklmnopqrstuvwxyz
  delimiter: " '"
translator:
  dictionary: wahoo_{baseline}
  enable_user_dict: false
  enable_sentence: true
  enable_completion: false
menu:
  page_size: 9
'''


def zip_tree(folder, archive):
    # Fixed timestamps and mode make archives independent of build time and host.
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(folder.rglob('*')):
            if p.is_file():
                info = zipfile.ZipInfo(folder.name+'/'+p.relative_to(folder).as_posix(), (2026, 12, 14, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, p.read_bytes(), compresslevel=9)


def copy_main(folder, lock):
    source = ROOT/'candidates/wahoo_main'
    manifest = trial.read_json(source/'manifest.json')
    if manifest['package'] != 'wahoo_main' or manifest['baseline'] != 'simplified':
        raise ValueError('Invalid simplified main dictionary')
    for name, entry in manifest['artifacts'].items():
        trial.check_file(source, name, entry['sha256'])
    metadata = folder/'metadata/wahoo_main'
    for name in ['changes.json', 'provenance.tsv']:
        archive = source/(name+'.gz')
        with gzip.open(archive, 'rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != manifest['uncompressed'][name]['sha256']:
                raise ValueError('Invalid compressed main metadata: '+name)
        copy(archive, metadata/archive.name)
    for name in ['manifest.json', 'NOTICE.md', 'parent-snapshot.lock.json']:
        copy(source/name, metadata/name)
    for name in ['LICENSE', 'upstream_base.dict_header.txt', 'upstream_ext.dict_header.txt']:
        copy(source/name, folder/'licenses/wahoo_main'/name)
    text = (source/'wahoo_main.dict.yaml').read_text(encoding='utf-8')
    write(folder/'rime/wahoo_main.dict.yaml', version_dictionary(text, 'wahoo_main', lock['version']))


def check_payloads(folder, packages, lock):
    for package in packages:
        path = folder/'rime'/(NAMES[package]+'.dict.yaml')
        body = path.read_bytes().split(b'\n...\n', 1)[1]
        if hashlib.sha256(body).hexdigest() != lock['dictionary_payload_sha256'][package]:
            raise ValueError('Unexpected release payload: '+package)


def build(destination):
    lock = trial.read_json(ROOT/'release.json')
    version = lock['version']
    standard_chars.build(ROOT, check=True)
    if trial.read_json(ROOT/'sources-8105.lock.json')['version'] != version:
        raise ValueError('Character package version differs from release version')
    if (ROOT/'VERSION').read_text(encoding='utf-8').strip() != version:
        raise ValueError('VERSION does not match release.json')
    for name, digest in lock['inputs'].items():
        trial.check_file(ROOT, name, digest)
    config_path = ROOT/next(n for n in lock['inputs'] if 'release-overrides' in n)
    exclusion_path = ROOT/'quality/wahoo-user-exclusions-v1.json'
    config = trial.read_json(config_path)
    exclusions = trial.read_json(exclusion_path)
    if config['baseline_policy'] != lock['baseline_policy']:
        raise ValueError('Release baseline policy mismatch')
    destination = destination.resolve()
    if destination.exists():
        raise ValueError('Output exists; choose a new directory')
    if not destination.is_relative_to((ROOT/'reports').resolve()) or destination == ROOT/'reports':
        raise ValueError('Build staging must be a new child of local reports/')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.release-', dir=destination.parent) as tmp:
        tmp = Path(tmp)
        stage = tmp/'artifacts'
        stage.mkdir()
        for baseline, packages in PACKAGES.items():
            folder = stage/f'wahoo-lexicon-{version}-{baseline}'
            folder.mkdir()
            write(folder/'VERSION', version+'\n')
            copy(ROOT/'licenses/GPL-3.0.txt', folder/'licenses/GPL-3.0.txt')
            if baseline == 'traditional':
                copy(ROOT/'sources.lock.json', folder/'metadata/sources.lock.json')
                copy(ROOT/'LICENSE', folder/'LICENSE')
                item, = [i for i in config['inputs'] if i['package'] == 'luna']
                if item['baseline'] != baseline or item['source'] != 'luna':
                    raise ValueError('Expected traditional Luna input')
                overrides_path = folder/'metadata/overrides.json'
                exclusions_path = folder/'metadata/exclusions.json'
                write_json(overrides_path, {
                    'schema_version': 2, 'version': version, 'baseline_policy': config['baseline_policy'],
                    'inputs': [item], 'changes': [c for c in config['changes'] if c['package'] == 'luna']})
                write_json(exclusions_path, {
                    **exclusions, 'changes': [c for c in exclusions['changes'] if c['package'] == 'luna']})
                trial.build(ROOT, overrides_path, tmp/'trial', exclusions_path)
                built = tmp/'trial/luna'
                text = (built/'wahoo_trial_luna.dict.yaml').read_text(encoding='utf-8')
                write(folder/'rime/wahoo_traditional.dict.yaml', version_dictionary(text, NAMES['luna'], version))
                copy(built/'record-map.tsv', folder/'metadata/luna/record-map.tsv')
                copy(built/'essay.txt', folder/'rime/essay.txt')
                for filename in ('LICENSE', 'AUTHORS'):
                    copy(built/filename, folder/'licenses/luna'/filename)
                    copy(ROOT/'data/upstream/essay'/filename, folder/'licenses/essay'/filename)
            else:
                copy(ROOT/'candidates/wahoo_main/LICENSE', folder/'LICENSE')
                copy_main(folder, lock)
                chars = ROOT/'candidates/wahoo_ice_8105'
                copy(chars/'wahoo_ice_8105.dict.yaml', folder/'rime/wahoo_ice_8105.dict.yaml')
                for filename in ('provenance.tsv', 'manifest.json', 'NOTICE.md'):
                    copy(chars/filename, folder/'metadata/wahoo_ice_8105'/filename)
                for filename in ('LICENSE', 'UNICODE-LICENSE', 'upstream_8105_header.txt', 'upstream_custom_phrase_header.txt'):
                    copy(chars/filename, folder/'licenses/wahoo_ice_8105'/filename)
                copy(ROOT/'sources-8105.lock.json', folder/'metadata/sources-8105.lock.json')
                copy(ROOT/'data/upstream/unicode-17.0.0/kTGH.txt', folder/'metadata/wahoo_ice_8105/kTGH.txt')
                write(folder/'rime/wahoo_simplified.dict.yaml',
                      '---\nname: wahoo_simplified\nversion: "'+version+'"\nsort: by_weight\n'
                      'use_preset_vocabulary: false\nimport_tables:\n'+
                      ''.join('  - '+NAMES[p]+'\n' for p in packages)+'...\n')
            write(folder/'rime'/f'wahoo_{baseline}.schema.yaml', schema(baseline, version))
            write(folder/'rime/default.custom.yaml',
                  'patch:\n  schema_list:\n    - schema: wahoo_'+baseline+'\n')
            check_payloads(folder, packages, lock)
            names = [NAMES[p]+'.dict.yaml' for p in packages]
            write_json(folder/'metadata/profile.json', {
                'version': version, 'baseline': baseline, 'source': 'luna' if baseline == 'traditional' else 'ice',
                'schema': 'wahoo_'+baseline, 'dictionaries': names,
                'automatic_script_conversion': False, 'cross_baseline_loading': False})
            label = '朙月繁体' if baseline == 'traditional' else '雾凇简体'
            if baseline == 'simplified':
                details = ('简体入口只加载 wahoo_ice_8105 和 wahoo_main。升级时请移除旧方案中对前三批候选库的导入，以免重复加载。\n\n'
                           '主词库来自雾凇，部分读音经过审校，部分权重按用户提供的对比表或同词已有读音调整。'
                           '逐行来源和改动记录位于 metadata/wahoo_main/ 下的 provenance.tsv.gz 和 changes.json.gz。'
                           '该目录中的 manifest.json 描述源快照，发布包文件请按根目录 build-manifest.json 核验。\n\n'
                           '规范单字取自雾凇。呣 m 取自同版本 custom_phrase.txt，保留空权重。'
                           '字集依据 Unicode kTGH，映射沿用 Unicode License V3。雾凇数据沿用 GPL-3.0-only。')
            else:
                details = ('繁体包单独加载朙月和原配 essay，沿用上游 LGPL 第3版声明。'
                           '读音修正与排除项见 metadata/overrides.json 和 metadata/exclusions.json。'
                           '朙月逐条来源见 metadata/luna/record-map.tsv。原始 essay 中不能编码的条目可能产生警告。')
            write(folder/'README.md', f'''# Wahoo Lexicon v{version} · {label}

请在独立的 Rime 用户目录中复制本包 rime/ 下的文件，重新部署并选择 wahoo_{baseline}。
请勿覆盖日常使用的 default.custom.yaml 或 essay.txt。随包的最小测试方案关闭了用户学习和补全。

{details}

简繁两个包分别加载，不自动转换字形，不跨体系合并或转移权重。本包不包含输入法程序。

从 https://github.com/WahooLexicon/wahoo-lexicon 的 v{version} 标签获取源代码，使用 Python 3.12 运行 `python tools/build_release.py --output-dir reports/release-build` 可重建两个 ZIP。
''')
            write(folder/'NOTICE.md', f'''# 来源与修改声明 · v{version} · {label}

{details}

词典名称、版本头和测试配置由 Wahoo Lexicon 提供。原作者声明和许可见 licenses/。各部分沿用各自许可。
''')
            files = {p.relative_to(folder).as_posix(): trial.sha(p)
                     for p in sorted(folder.rglob('*')) if p.is_file()}
            write_json(folder/'build-manifest.json', {
                'version': version, 'channel': lock['channel'], 'baseline': baseline,
                'source_repository': 'https://github.com/WahooLexicon/wahoo-lexicon',
                'source_tag': 'v'+version, 'release_lock_sha256': trial.sha(ROOT/'release.json'),
                'builder_sha256': trial.sha(Path(__file__)), 'files': files})
            zip_tree(folder, stage/(folder.name+'.zip'))
        write(stage/'SHA256SUMS', ''.join(trial.sha(p)+'  '+p.name+'\n' for p in sorted(stage.glob('*.zip'))))
        stage.rename(destination)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output_dir))
