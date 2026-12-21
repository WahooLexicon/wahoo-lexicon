# Wahoo Lexicon · 万豪词库

面向中文输入法的开放词库。仓库名称：**wahoo-lexicon**。

当前发布版本为 **v0.10.0**。朙月作为繁体基线，雾凇作为简体基线，分别构建和加载。旧 `dist/` 保留最初的朙月基线；复现历史发行内容请使用对应 Git 标签。

本版精简两套主库的显式源码：能够完整等价生成的普通读音改由各自独立词频表在 RIME 编译时生成，基础词频保持不变。保留基础编码、读音例外、特定读音百分比、英文／混合词及维持候选顺序所需的显式记录。

| 内容 | 简体 | 繁体 |
| --- | ---: | ---: |
| 显式主库读音记录（含混合词） | 136,679 | 68,750 |
| 本次由显式改为自动生成的读音记录 | 480,478 | 6,554 |
| 独立基础词频文本 | 614,966 | 445,187 |
| 独立加载的英文／混合词 | 405 | 406 |

上表的自动生成数量仅指本次移出显式主表的记录，不是繁体全部自动扩词数量。词频文本数和读音记录数不能相加作为不同词条总量。编译后仍保留完整词库，不据此宣称内存占用减少或输入加速。维护方法和可逆来源映射见[简体精简说明](docs/simplified-compaction.md)及[繁体精简说明](docs/traditional-compaction.md)。简体已包含8,105个规范单字，原空权重“呣 m”继续保留未赋基础值。

本版同步接入已审校的繁体单字字形、读音与百分比修订，为已有词频但缺少完整编码的词补充显式读音，并把“膻 tan”修正为“膻 shan”，保留其百分比。各项精确决定与来源保存在繁体主库 `metadata/`，旧来源快照保持原样。

简繁主库及各自词频表增加 `→`、`←`，编码均为 `jian tou`；主表权重留空，基础词频为本体系编辑估值。简体分别为20,000、19,000，繁体分别为1,500、1,400；精确记录见各主库 `metadata/arrow-admission-20261220.json`。

普通词条权重留空，基础值在各自独立词频表中维护，特定读音按需使用百分比。两套方案保持独立加载，不跨体系合并词条或权重。

## 版本构建

```sh
python tools/build_release.py --output-dir reports/release-build
```

从仓库中锁定的源文件及修正元数据构建，无需任何历史报告。输出两个独立包：

- `wahoo-lexicon-0.10.0-traditional.zip`：已整理并审校的朙月繁体工作副本及配套 essay。
- `wahoo-lexicon-0.10.0-simplified.zip`：已合并8105规范单字的万豪主词库、独立混合词表及配套词频。

从旧版升级时，请注意繁体词频文件已改名为 `wahoo_traditional_essay.txt`，简体方案显示“万豪简体”，繁体方案显示“萬豪繁體”。方案标识保持不变。

简体、繁体发行包分别把英文与中英混合词输出到 `wahoo_simplified_mixed.dict.yaml`、`wahoo_traditional_mixed.dict.yaml`，使用各自独立翻译器和 prism；两套源主表均保留全部英文／混合词；简繁可等价自动生成的中文记录分别按上述精简规则维护。请复制完整 `rime/` 文件并使用随包方案，不要将混合词表重新导入中文拼音字典。分流保留原编码与词频，具体加载方式见[简体混合词加载说明](docs/simplified-mixed-loading.md)和[繁体混合词加载说明](docs/traditional-mixed-loading.md)。

当前源码的随包方案新增 `librime-lua` 运行依赖，用 `lua/wahoo_mixed.lua` 只拦截混合词翻译器产生的组句候选；中文组句及已有混合词编码保留。请完整复制 `rime/` 目录，模块会自动加载，无需覆盖已有 `rime.lua`。此修订自v0.10.0起随包提供，旧版附件保持原样。仅验证构建目录时可运行 `python tools/build_release.py --output-dir reports/runtime-check --no-archives`，不生成 ZIP。

**配套词频是完整部署所必需的文件。** 请将同一发行包的主表、入口字典、混合词表和 `wahoo_simplified_essay.txt` 或 `wahoo_traditional_essay.txt` 一起复制并重新部署。遗漏、改名或错配词频文件，可能在重新编译时导致自动生成词缺失，并改变显式空权重／百分比记录的基础值；部署结束或旧编译缓存仍可使用，都不代表新词库完整。混合表的 `vocabulary` 同样用于读取基础词频，应保留。

Lua 模块采用 GNU LGPL 第3版，发行包提供 `licenses/wahoo-runtime/LICENSE`、`licenses/wahoo-runtime/NOTICE.md` 及模块源码；模块许可不替代简体数据的 GPL-3.0-only 声明。各包的 `docs/` 目录随附对应体系的精简维护说明。

每个包包括带版本号的词典、最小 Rime 测试配置、逐记录映射、许可及构建文件哈希。请分别使用独立测试用户目录；不合并简繁、运行时不自动转字形、不跨体系转移权重。繁体词典及 essay 已按批准方案完成 OpenCC s2t 字形整理与本体系内去重，词典保留精确字形例外并接入历史审校决定；发布构建核验固定工作副本并按精确记录分流加载，无需安装 OpenCC。未启用间隔号补充。数据源包含的不可编码记录可能产生继承警告。

[版本锁](release.json)、[修正配置](quality/wahoo-release-overrides-v0.2.0.json)与[用户排除配置](quality/wahoo-user-exclusions-v1.json)可复现发布内容。仅两个词库 ZIP 及 `SHA256SUMS` 属于下载资产。

## 初始基线

An open Chinese input-method lexicon based on a pinned Luna Pinyin snapshot, with provenance, reproducible builds, and structural validation.

## 基线数据

| 项目 | 数量 |
| --- | ---: |
| 词典记录（词语＋读音） | 70,740 |
| 不同词语文本 | 62,077 |
| 重复词语＋读音组合 | 0 |
| essay 预设词汇／频次记录 | 442,532 |

这些数量属于不同数据集，不能相加作为“独立词条总量”。精确版本和 SHA-256 见 [sources.lock.json](sources.lock.json)。

## 构建与检查

完整版本发布构建使用 Python 3.12，无第三方依赖；候选分析流程另需 OpenCC 1.4.2，依赖见 `requirements-analysis.txt`，用法见 `analysis/README.md`。以下命令仅重建历史朙月基线。

```sh
python tools/build.py
python tools/build.py --check
```

构建先验证上游文件哈希和字段格式，再生成：

- `dist/wahoo_core.dict.yaml`：字典名改为 `wahoo_core`，增加来源说明；词条内容不变，文本行尾统一为 LF。
- `dist/essay.txt`：配套上游预设词汇和频次数据，逐字节保留。
- `dist/LICENSE`、`dist/licenses/GPL-3.0.txt`：LGPL 第3版及其引用的 GPL 第3版全文。
- `dist/AUTHORS.*.txt`、`dist/NOTICE.md`、`dist/sources.lock.json`：原始作者声明、修改说明和来源获取信息。
- `reports/baseline.json`：统计、输出哈希及已知限制。

`--check` 可在本地检查提交的产物是否与固定输入完全一致。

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
candidates/          简体/繁体主词库工作副本、历史候选、逐条来源与许可全文
data/upstream/       原样上游数据、许可和作者声明
sources.lock.json    初始朙月基线的上游提交号、路径和校验值
tools/build_release.py  正式简体/繁体发行包构建入口
tools/build.py          历史朙月基线构建与结构校验
dist/                历史朙月基线生成数据及配套许可、作者和来源材料
reports/             构建时本地生成，不随仓库分发
licenses/            GPL 补充许可全文
NOTICE.md            来源、修改与许可范围
CONTRIBUTING.md      数据贡献和纠错规则
ROADMAP.md           后续质量建设计划
```

## 来源与许可

本仓库包含不同许可的组成部分，不能以根目录的 LGPL 许可证概括全部词库。

| 内容 | 来源与适用许可 |
| --- | --- |
| 简体主词库、配套 `wahoo_simplified_essay.txt` 及其发行词典 | 以雾凇拼音（iDvel/rime-ice）为基线，按 **GPL-3.0-only（仅 GNU GPL 第 3 版）** 发布；筛选、修订、拆表及词频迁移不将其改为 LGPL。见[简体来源与修改说明](candidates/wahoo_main/NOTICE.md)及[GPL 许可全文](candidates/wahoo_main/LICENSE)。 |
| 繁体朙月基线词库及配套词频 | 来自 rime/rime-luna-pinyin 与 rime/rime-essay，沿用 **LGPL 第 3 版**；见[繁体来源与修改说明](candidates/wahoo_main_traditional/NOTICE.md)。 |
| 本项目原创工具、说明及朙月基线修改 | 按根 [LICENSE](LICENSE) 中的 LGPL 第 3 版发布，不替代雾凇衍生数据的 GPL-3.0-only。 |
| 其他第三方材料 | 保留各自适用许可与署名；例如规范单字映射采用 Unicode License V3。 |

各部分保留上游作者声明、许可证和文件内致谢，详见 [NOTICE.md](NOTICE.md)。LGPL 引用的 GPL 第 3 版全文另见 [licenses/GPL-3.0.txt](licenses/GPL-3.0.txt)。本项目不会把第三方数据重新声明为无条件授权，也不对任意闭源集成方式作合规保证。

Wahoo Lexicon 是独立词库项目，不包含万豪输入法程序代码，也不代表 Rime 官方项目。

## 简繁双基线原则

**朙月作为繁体基线，雾凇作为简体基线，两条线独立维护，互不取代。** 比较键只用于差异复核与关联，不用于覆盖另一方的词形、读音或权重。每项修正必须对应本基线的具体记录和适用依据；跨基线不同不等于错误。基线名称是维护分工，不表示源文件每个字形都是纯繁或纯简。

## 数据建设规范与历史候选

- [繁体词库词频规范](docs/traditional-frequency-policy.md)：基础词频与特定读音权重的维护规则。
- [核心数据标准 v0.1](docs/core-data-standard-v0.1.md)：计数口径、简繁地区规则、来源与审核字段。
- [分析流程](analysis/README.md)：固定输入、独立缓存及复现说明。

早期“80万”目标已取消，后续以约30万词的主词库为整理方向；这一目标不代表当前实际词条数量。现有 `dist/` 仍为历史朙月基线，当前发行内容以版本包及两套主词库为准。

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

安装requirements-analysis.txt后运行`python tools/build_ice_frost_extra.py --fetch`；已有缓存可省略`--fetch`。使用`--check`重建比较。与朙月的重复、字形差异和新增读音仅做标记，尚未正式合入dist。

## 第三批雾凇候选成果

[wahoo_ice_clover_extra](candidates/wahoo_ice_clover_extra/NOTICE.md)取雾凇base/ext与四叶草1.1.4全部默认词典的文本交集，再排除前两批的全部NFC＋t2s比较键。词形、拼音及权重仅来自雾凇；四叶草仅作文本存在性筛选。

- [第三批词典](candidates/wahoo_ice_clover_extra/wahoo_ice_clover_extra.dict.yaml)
- [逐条来源表](candidates/wahoo_ice_clover_extra/wahoo_ice_clover_extra.provenance.tsv)
- [构建清单](candidates/wahoo_ice_clover_extra/manifest.json)
- [固定输入与前两批排除版本](analysis/ice-clover.lock.json)

来源表区分基础词典匹配与仅扩展词典匹配，保留与朙月的重复、字形和新增读音标记。安装requirements-analysis.txt后运行`python tools/build_ice_clover_extra.py --fetch`；已有缓存可省略`--fetch`，`--check`可重建比较。候选包尚未合入正式dist，

## 本地修正试验版

[修正元数据](quality/wahoo-overrides-v2.json)按锁定版本和精确记录保存读音修正及分流策略。运行`python tools/build_reviewed_trial.py --output-dir reports/reviewed-trial-local`，可在本地生成保留逐条来源映射的分包试验版；详细行为见[质量工具说明](quality/README.md)。原始候选与正式dist不变，试验版尚未完成全库审校或输入效果验收，试验输出位于 `reports/`；版本词库由独立发布构建生成。


## 简体规范单字表

v0.9.0 已将[wahoo_ice_8105单字表](candidates/wahoo_ice_8105/NOTICE.md)的全部8,677条字音记录并入简体主库，4条同字同音记录合并保留一次。原单字表作为来源快照保留，当前构建包不再独立加载它。以Unicode 17.0.0的kTGH序号映射限定《通用规范汉字表》8105个字，保留固定雾凇版本的拼音、多音记录及原权重关系；不从朙月转换或借用。呣m来自同一雾凇版本的custom_phrase.txt，保留空权重，迁入普通词典，不带入短语置顶优先级。

[来源锁](sources-8105.lock.json)与[逐条来源](candidates/wahoo_ice_8105/provenance.tsv)可核验每个字的规范序号、层级和原始行。运行`python tools/build_ice_8105.py --check`检查已生成字表；发布构建自动核验。表内覆盖不等于所有多音读法均完成审校，现有词库的表外多字词仍保留。

## 万豪简体主词库工作副本

v0.9.0 已将简体旧权重迁入独立的 `wahoo_simplified_essay.txt`，普通词条权重留空，仅以百分比保留特定读音的旧权重差异；8105单字的基础值同样取本体系同字原权重最大值，原零权重读音保留为0%。基础值来自简体主库及雾凇单字表旧权重，不采用简体化Rime essay数值。请完整使用构建包内词频表及入口配置，规则见[简体词库词频规范](docs/simplified-frequency-policy.md)。已发布v0.8.0附件保持原样。

[主词库](candidates/wahoo_main/wahoo_main.dict.yaml)以雾凇为基线，保留既有词语和审校读音，并追加独立署名的新词及整理后的权重。简体中文入口仅导入已分流的 `wahoo_main`，混合词由 `wahoo_simplified_mixed` 独立翻译器加载，两表共用简体配套词频。从旧版升级时，请使用新包的入口文件，移除 `wahoo_ice_8105` 和前三批候选词库的重复导入。请参阅[来源和使用说明](candidates/wahoo_main/NOTICE.md)。

v0.6.0 新增简体词汇由豆包大模型从公开网页资料分批收集整理，经人工审核、整理，并由 CODEX 协助添加词条、调整权重。

随包最小测试方案使用字母输入。

## 万豪繁体主词库工作副本

[繁体主词库](candidates/wahoo_main_traditional/wahoo_main_traditional.dict.yaml)以锁定的朙月原版为基础，保留原有繁体记录和配套 essay，并保留 v0.5.0 已追加的新词。

v0.5.0 新增繁体词汇由豆包大模型从公开网页资料分批收集整理，经人工审核、整理，并由 CODEX 协助添加词条、调整权重。

[来源与修改说明](candidates/wahoo_main_traditional/NOTICE.md)及逐条来源元数据支持追溯，发布文件可按随包的 `build-manifest.json` 核验。
