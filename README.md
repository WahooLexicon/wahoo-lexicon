# Wahoo Lexicon · 万豪词库

面向中文输入法的开放词库。仓库名称：**wahoo-lexicon**。

当前构建版本：**v0.4.0**（源码准备完成，尚未发布 GitHub Release）。朙月作为繁体基线、雾凇作为简体基线，分别构建和加载。版本构建应用精确记录修正及用户不收录决定；尚未接入万豪输入法，也尚未完成日常词句排序验收。旧 `dist/` 继续保留最初的朙月基线，不是本版本发布包。

## 版本构建

```sh
python tools/build_release.py --output-dir reports/release-build
```

从仓库中锁定的源文件及修正元数据构建，无需任何历史报告。输出两个独立包：

- `wahoo-lexicon-0.4.0-traditional.zip`：已整理并审校的朙月繁体工作副本及配套 essay。
- `wahoo-lexicon-0.4.0-simplified.zip`：万豪主词库和独立的 8105 字规范单字表。

每个包包括带版本号的词典、最小 Rime 测试配置、逐记录映射、许可及构建文件哈希。请分别使用独立测试用户目录；不合并简繁、运行时不自动转字形、不跨体系转移权重。繁体词典及 essay 已按批准方案完成 OpenCC s2t 字形整理与本体系内去重，词典保留精确字形例外并接入历史审校决定；发布构建直接核验并打包固定工作副本，无需安装 OpenCC。未启用间隔号补充和混合文字原型。数据源包含的不可编码记录可能产生继承警告。

[版本锁](release.json)、[修正配置](quality/wahoo-release-overrides-v0.2.0.json)与[用户排除配置](quality/wahoo-user-exclusions-v1.json)可复现发布内容。仅两个词库 ZIP 及 `SHA256SUMS` 属于下载资产；审校、比较、统计和验证报告全部保留本地，不上传 GitHub。

## 初始基线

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

本项目尚未接入万豪输入法。版本包用于独立 Rime 测试，完整输入体验仍需评估。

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

## 简繁双基线原则

**朙月作为繁体基线，雾凇作为简体基线，两条线独立维护，互不取代。** 比较键只用于差异复核与关联，不用于覆盖另一方的词形、读音或权重。每项修正必须对应本基线的具体记录和适用依据；跨基线不同不等于错误。基线名称是维护分工，不表示源文件每个字形都是纯繁或纯简。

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

## 质量扫描与审核队列

简繁双体系必须独立：朙月作为繁体基线，雾凇作为简体基线，分别审校、构建和加载；不得合并为一个默认词库，不得跨体系去重、合并权重或互相替代。词条含有繁体字不代表自动迁入繁体体系，来源归属继续保留。

[质量扫描说明](quality/README.md)介绍朙月基线及三批候选的全量检查、问题优先级和可复现抽样。当前优先运行`python tools/scan_baselines.py --output-dir reports/baseline-review-local`，分别生成朙月繁体和雾凇简体的审核队列；跨基线差异另存对照表，不用于互相覆盖。原`tools/scan_quality.py`保留用于早期混合比较；规则配置见[quality/rules-v1.json](quality/rules-v1.json)。扫描保留全部原始记录，所有比较组均为待审，不自动删除、改音、调权或合入dist。全部生成的分析和审核材料只保存于reports/，不提交GitHub。


## 本地修正试验版

[修正元数据](quality/wahoo-overrides-v2.json)按锁定版本和精确记录保存读音修正及分流策略。运行`python tools/build_reviewed_trial.py --output-dir reports/reviewed-trial-local`，可在本地生成保留逐条来源映射的分包试验版；详细行为见[质量工具说明](quality/README.md)。原始候选与正式dist不变，试验版尚未完成全库审校或输入效果验收，本地试验材料保存在reports/；版本词库由独立发布构建按明确文件清单打包，报告不属于发布内容。


## 简体规范单字表

简体包导入独立的[wahoo_ice_8105单字表](candidates/wahoo_ice_8105/NOTICE.md)。以Unicode 17.0.0的kTGH序号映射限定《通用规范汉字表》8105个字，保留固定雾凇版本的拼音、权重和多音记录；不从朙月转换或借用。呣m来自同一雾凇版本的custom_phrase.txt，保留空权重，迁入普通词典，不带入短语置顶优先级。

[来源锁](sources-8105.lock.json)与[逐条来源](candidates/wahoo_ice_8105/provenance.tsv)可核验每个字的规范序号、层级和原始行。运行`python tools/build_ice_8105.py --check`检查已生成字表；发布构建自动核验。表内覆盖不等于所有多音读法均完成审校，现有词库的表外多字词仍保留。

## 万豪简体主词库工作副本

[主词库](candidates/wahoo_main/wahoo_main.dict.yaml)保留雾凇来源的词语和审校读音，并采用整理后的权重。v0.4.0 简体包继续仅加载 `wahoo_ice_8105` 和 `wahoo_main`。从旧版升级时，请使用新包的入口文件，避免重复加载前三批候选词库。请参阅[来源和使用说明](candidates/wahoo_main/NOTICE.md)。

## 万豪繁体主词库工作副本

[繁体主词库](candidates/wahoo_main_traditional/wahoo_main_traditional.dict.yaml)以锁定的朙月原版为基础，保存字形整理、精确记录修正和分流后的结果。[来源与修改说明](candidates/wahoo_main_traditional/NOTICE.md)及该目录的逐条来源、改动记录支持追溯。v0.4.0 繁体包从此副本构建，配套 essay 使用同一整理流程的结果。历史来源锁中的路径和哈希描述当时快照，不是当前发布文件；当前文件按版本锁和发布包根目录 build-manifest.json 核验。
