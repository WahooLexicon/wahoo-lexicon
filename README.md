# Wahoo Lexicon · 万豪词库

面向中文输入法的开放词库。仓库名称：**wahoo-lexicon**。

当前阶段：**0.1.0 基线建设**。以官方朙月拼音 `luna_pinyin.dict.yaml` 为基础，保留原始词条、读音、比例权重和字形，配套固定版本的 Rime essay 数据。正式dist尚未进行简体化、合并其他词库或输入体验优化；结构校验通过不代表首选命中率或整句效果已经达标。

An open Chinese input-method lexicon based on a pinned Luna Pinyin snapshot, with provenance, reproducible builds, and structural validation.

## 基线数据

| 项目 | 数量 |
| --- | ---: |
| 词典记录（词语＋读音） | 70,740 |
| 不同词语文本 | 62,077 |
| 重复词语＋读音组合 | 0 |
| essay 预设词汇／频次记录 | 442,532 |

这些数量属于不同数据集，不能相加作为“独立词条总量”。精确版本和 SHA-256 见 [sources.lock.json](sources.lock.json)。统计报告仅在本地生成，不提交GitHub。

## 构建与检查

需要 Python 3.10 或更新版本，无第三方依赖。

```sh
python tools/build.py
python tools/build.py --check
```

构建先验证上游文件哈希和字段格式，再生成：

- `dist/wahoo_core.dict.yaml`：字典名改为 `wahoo_core`，增加来源说明；词条内容不变，文本行尾统一为 LF。
- `dist/essay.txt`：配套上游预设词汇和频次数据，逐字节保留。
- `reports/baseline.json`：统计、输出哈希及已知限制，仅本地保存。

CI 使用 `--check` 检查提交的产物是否与固定输入完全一致。

## 在 Rime 中试验

请使用独立测试用户目录，先备份已有配置。在已安装朙月拼音及其依赖的 Rime 环境中，将上述两个 dist 数据文件放入测试用户目录，并在测试方案的 translator 配置里设置：

```yaml
translator:
  dictionary: wahoo_core
```

重新部署后测试。词典仍使用 `use_preset_vocabulary: true`，因此 essay 数据属于本基线的配套输入。字形沿用上游；简体输出需要测试方案配置相应 OpenCC 转换。方案规则、简拼、用户学习与上下文排序均会影响结果，本仓库暂不提供完整输入方案。

本项目尚未接入万豪输入法，也尚未完成 Rime 运行时验收。

## 目录

```text
data/upstream/       原样上游数据、许可和作者声明
sources.lock.json    上游提交号、路径、校验值
tools/build.py       可重复构建与结构校验
dist/                供试验使用的生成数据
reports/             本地统计报告（Git忽略）
licenses/            GPL 补充许可全文
NOTICE.md            来源、修改与许可范围
CONTRIBUTING.md      数据贡献和纠错规则
ROADMAP.md           后续质量建设计划
```

## 来源与许可

词典来自 [rime/rime-luna-pinyin](https://github.com/rime/rime-luna-pinyin)，配套词频来自 [rime/rime-essay](https://github.com/rime/rime-essay)。上游 LICENSE 为 LGPL 第 3 版；本项目保留原始 AUTHORS、LICENSE 和文件内致谢。详见 [NOTICE.md](NOTICE.md)。

本仓库原创代码、说明及朙月基线修改按 LGPL 第 3 版发布；第三方候选数据遵循各自声明，雾凇候选包的许可及来源见其NOTICE。根 [LICENSE](LICENSE) 是 LGPL 全文，其引用的 GPL 第 3 版全文位于 [licenses/GPL-3.0.txt](licenses/GPL-3.0.txt)。本项目不会把第三方数据重新声明为无条件授权，也不对任意闭源集成方式作合规保证。

Wahoo Lexicon 是独立词库项目，不包含万豪输入法程序代码，也不代表 Rime 官方项目。

## 80万简繁基础词库建设

- [核心数据标准 v0.1](docs/core-data-standard-v0.1.md)：计数口径、简繁地区规则、来源与审核字段。
- [分析流程](analysis/README.md)：固定输入、独立缓存及复现说明。

当前是候选研究阶段，尚未筛出80万词成品，现有 dist 仍为朙月原始基线。

## 雾凇交集候选包

已建立独立的 [wahoo_ice_common候选包](candidates/wahoo_ice_common/NOTICE.md)。词条、拼音和权重仅提取自固定版本雾凇base/ext；万象仅用于文本存在性筛选。保留全部匹配的雾凇原始记录及逐行来源，不采用万象读音、权重或词形。

- [候选词典](candidates/wahoo_ice_common/wahoo_ice_common.dict.yaml)
- [完整来源表](candidates/wahoo_ice_common/wahoo_ice_common.provenance.tsv)
- [构建清单](candidates/wahoo_ice_common/manifest.json)

安装requirements-analysis.txt并缓存锁定输入后，运行`python tools/build_ice_common.py`生成；加`--check`可重建比较。候选包尚未合入dist，也不代表已通过简繁、读音或输入效果验收。

## 第二批雾凇候选成果

[wahoo_ice_frost_extra](candidates/wahoo_ice_frost_extra/NOTICE.md)取雾凇base/ext中同时出现在白霜base/ext的文本，排除第一批wahoo_ice_common已有的全部比较键。词形、拼音及权重仅来自雾凇；白霜只提供文本存在性筛选条件。

- [第二批词典](candidates/wahoo_ice_frost_extra/wahoo_ice_frost_extra.dict.yaml)
- [逐条来源表](candidates/wahoo_ice_frost_extra/wahoo_ice_frost_extra.provenance.tsv)
- [构建清单](candidates/wahoo_ice_frost_extra/manifest.json)
- [固定输入与第一批排除版本](analysis/ice-frost.lock.json)

安装requirements-analysis.txt后运行`python tools/build_ice_frost_extra.py --fetch`；已有缓存可省略`--fetch`。使用`--check`重建比较。与朙月的重复、字形差异和新增读音仅做标记，尚未正式合入dist。统计报告仅在本地reports/保存。

## 第三批雾凇候选成果

[wahoo_ice_clover_extra](candidates/wahoo_ice_clover_extra/NOTICE.md)取雾凇base/ext与四叶草1.1.4全部默认词典的文本交集，再排除前两批的全部NFC＋t2s比较键。词形、拼音及权重仅来自雾凇；四叶草仅作文本存在性筛选。

- [第三批词典](candidates/wahoo_ice_clover_extra/wahoo_ice_clover_extra.dict.yaml)
- [逐条来源表](candidates/wahoo_ice_clover_extra/wahoo_ice_clover_extra.provenance.tsv)
- [构建清单](candidates/wahoo_ice_clover_extra/manifest.json)
- [固定输入与前两批排除版本](analysis/ice-clover.lock.json)

来源表区分基础词典匹配与仅扩展词典匹配，保留与朙月的重复、字形和新增读音标记。安装requirements-analysis.txt后运行`python tools/build_ice_clover_extra.py --fetch`；已有缓存可省略`--fetch`，`--check`可重建比较。候选包尚未合入正式dist，统计报告仅在本地reports/保存。
