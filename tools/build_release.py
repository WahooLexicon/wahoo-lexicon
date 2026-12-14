#!/usr/bin/env python3
"""Build two versioned release archives from pinned repository inputs only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

import build_reviewed_trial as trial
import build_ice_8105 as standard_chars

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {'traditional': ['luna'], 'simplified': [
    'wahoo_ice_common', 'wahoo_ice_frost_extra', 'wahoo_ice_clover_extra']}
NAMES = {'luna': 'wahoo_traditional', 'wahoo_ice_common': 'wahoo_ice_common',
         'wahoo_ice_frost_extra': 'wahoo_ice_frost_extra',
         'wahoo_ice_clover_extra': 'wahoo_ice_clover_extra'}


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
    result = '\n'.join(prefix+header)+'\n...\n'+body
    assert len(result.splitlines()) == len(text.splitlines())
    return result


def schema(baseline, version):
    return f'''schema:
  schema_id: wahoo_{baseline}
  name: Wahoo {'繁體' if baseline == 'traditional' else '简体'} 测试版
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
        trial.build(ROOT, config_path, tmp/'trial', exclusion_path)
        stage = tmp/'artifacts'
        stage.mkdir()
        for baseline, packages in PACKAGES.items():
            folder = stage/f'wahoo-lexicon-{version}-{baseline}'
            folder.mkdir()
            write(folder/'VERSION', version+'\n')
            copy(ROOT/'sources.lock.json', folder/'metadata/sources.lock.json')
            copy(ROOT/'licenses/GPL-3.0.txt', folder/'licenses/GPL-3.0.txt')
            if baseline == 'traditional':
                copy(ROOT/'LICENSE', folder/'LICENSE')
            else:
                copy(ROOT/'candidates/wahoo_ice_common/LICENSE', folder/'LICENSE')
            package_inputs = [i for i in config['inputs'] if i['package'] in packages]
            package_changes = [c for c in config['changes'] if c['package'] in packages]
            write_json(folder/'metadata/overrides.json', {
                'schema_version': 2, 'version': version, 'baseline_policy': config['baseline_policy'],
                'inputs': package_inputs, 'changes': package_changes})
            write_json(folder/'metadata/exclusions.json', {
                **exclusions, 'changes': [c for c in exclusions['changes'] if c['package'] in packages]})
            for item in package_inputs:
                package = item['package']
                name = NAMES[package]
                built = tmp/'trial'/package
                dictionary = next(built.glob('*.dict.yaml'))
                text = dictionary.read_text(encoding='utf-8')
                body = text.split('\n...\n', 1)[1].encode('utf-8')
                if hashlib.sha256(body).hexdigest() != lock['dictionary_payload_sha256'][package]:
                    raise ValueError('Release payload differs from selected trial: '+package)
                write(folder/'rime'/f'{name}.dict.yaml', version_dictionary(text, name, version))
                copy(built/'record-map.tsv', folder/'metadata'/package/'record-map.tsv')
                source = (ROOT/item['dictionary']).parent
                for filename in ('LICENSE', 'AUTHORS', 'upstream_base.dict_header.txt', 'upstream_ext.dict_header.txt'):
                    if (source/filename).is_file():
                        copy(source/filename, folder/'licenses'/package/filename)
                if 'provenance' in item:
                    copy(ROOT/item['provenance'], folder/'metadata'/package/'source-provenance.tsv')
                if package == 'luna':
                    copy(built/'essay.txt', folder/'rime/essay.txt')
                    for filename in ('LICENSE', 'AUTHORS'):
                        copy(ROOT/'data/upstream/essay'/filename, folder/'licenses/essay'/filename)
            if baseline == 'simplified':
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
                      'use_preset_vocabulary: false\nimport_tables:\n  - wahoo_ice_8105\n'+
                      ''.join('  - '+NAMES[p]+'\n' for p in packages)+'...\n')
            write(folder/'rime'/f'wahoo_{baseline}.schema.yaml', schema(baseline, version))
            write(folder/'rime/default.custom.yaml',
                  'patch:\n  schema_list:\n    - schema: wahoo_'+baseline+'\n')
            names = (['wahoo_ice_8105.dict.yaml'] if baseline == 'simplified' else []) + [NAMES[p]+'.dict.yaml' for p in packages]
            write_json(folder/'metadata/profile.json', {
                'version': version, 'baseline': baseline, 'source': 'luna' if baseline == 'traditional' else 'ice',
                'schema': 'wahoo_'+baseline, 'dictionaries': names,
                'automatic_script_conversion': False, 'cross_baseline_loading': False})
            label = '朙月繁体' if baseline == 'traditional' else '雾凇简体'
            character_note = ('简体包另含独立规范单字表wahoo_ice_8105；字集按Unicode kTGH限定，字音和权重来自雾凇。呣m由同源custom_phrase转入普通字典，保留空权重，不继承置顶优先级。其来源、许可与迁移说明见metadata/wahoo_ice_8105/。\n\n' if baseline == 'simplified' else '')
            character_license = ('简体单字表的字集依据Unicode kTGH，沿用Unicode License V3；拼音与权重来自雾凇，来源与完整上游声明见metadata/wahoo_ice_8105/及licenses/wahoo_ice_8105/。\n\n' if baseline == 'simplified' else '')
            write(folder/'README.md', f'''# Wahoo Lexicon v{version} · {label}

这是独立词库发布版，尚未接入万豪输入法，也未完成日常词句排序验收。

在单独的 Rime 测试用户目录中，复制本包 rime/ 下文件并重新部署，选择 wahoo_{baseline}。
使用单独目录，避免覆盖现有 default.custom.yaml 或 essay.txt。本包是最小拼音测试配置，默认关闭用户学习及补全；不包含编译二进制或输入法程序。

简体与繁体分别加载，不合并、不转换字形、不跨体系去重或调整权重。{label}是来源维护分工，不保证所有字形仅属于一种体系。

本包仅应用 metadata/overrides.json 和 metadata/exclusions.json 的精确源记录操作。未启用间隔号补充或混合文字原型；繁体包原有 essay 原样保留，其中不能编码的条目仍可能产生上游继承警告。不将尚未核实的补充新增为可输入词条。

{character_note}来源、逐条映射与许可见 metadata/、licenses/ 和 NOTICE.md。修改读音不转移原权重，排除记录不扩大到同名词。完整源数据和构建代码位于 https://github.com/WahooLexicon/wahoo-lexicon ，对应版本 v{version}；该标签应与本发布一同提供。

从对应源代码运行 python tools/build_release.py --output-dir reports/release-build 可重建两个独立 ZIP。构建不读取历史审校报告；生成的验证与审校报告不属于发布内容。
''')
            write(folder/'NOTICE.md', f'''# 来源与修改声明 · v{version}

本包基线：{label}。原始词条、权重及来源按精确记录保留；有限读音修正与隔离操作见 metadata/overrides.json；用户不收录决定见 metadata/exclusions.json。词典名称、版本头和测试配置由 Wahoo Lexicon 提供。

朙月及 essay 沿用上游 LGPL 第3版声明；雾凇数据沿用其 GPL-3.0-only 声明。各部分作者声明、原词典头部和许可全文在 licenses/。原创构建工具按仓库 LGPL 第3版发布。任何统一项目名称不替代第三方许可。

雾凇各批次的词形、读音和权重均来自雾凇；万象、白霜、四叶草仅作文本存在性筛选，不提供本包词条字段。源提交和哈希见 metadata/overrides.json 的 inputs。映射先由输出行到候选原行，再由 source-provenance.tsv 到雾凇原行；朙月直接映射到原词典行。

{character_license}来源仓库、作者和第三方组成声明按随附原文保留。本包不包含万豪输入法闭源程序，也不更改其许可。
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
