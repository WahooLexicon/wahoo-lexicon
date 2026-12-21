# Reviewed copy

Exact source-record pronunciation changes and routing decisions are in review_changes.json.
Parent transformation metadata is historical; provenance.tsv describes this output.
Upstream attribution and notices follow.

# Wahoo Lexicon traditional working copy

This local working copy starts from the pinned Rime Luna Pinyin dictionary and Rime essay sources.
Text fields are converted with OpenCC s2t; pronunciations and selected source weights are preserved.
Exact-source-row reviewed overrides are recorded in changes.json; exact converted keys are deduplicated with source-row provenance in the TSV files.
See metadata/sources.lock.json, changes.json, and the retained upstream license and author files.

# User-prepared traditional supplement

The project also includes user-supplied prepared word-list entries, separate from upstream Luna attribution. Exact admitted records, original supplied readings and segmentation origins, and user-selected weight operations are in metadata/doubao-20261215/. The earlier Luna entries and essay are preserved unchanged. Supplied source labels are not independently verified references; admission is not a claim of exhaustive pronunciation or everyday-ranking review.

In provenance.tsv, numeric source_lines retain the historical Luna meaning. Namespaced doubao-20261215 IDs refer to entries.tsv and provenance.jsonl; they are not Luna source line numbers. Existing license and upstream notices remain in effect for their respective material.

The subsequent user-supplied supplement from 補充.txt (original filename: 补充.txt) is recorded in metadata/supplement-20261215/. Its namespaced source IDs refer to original text-file line numbers. Pinyin assignment and weight origins are recorded per entry: exact traditional essay frequencies where available, otherwise the preceding supplement default of 500. The user requested admission of all missing exact forms, including the previously deferred 鬥內 and 綜閤家居照顧 spellings; their earlier concerns remain documented in the provenance. All prior entries and essay bytes are preserved.

# v0.7.0 繁体词频修订

以上补充批次说明记录其历史收录状态。本次保持词形和拼音，清空这些普通新词的字典固定权重，基础词频改由 essay 提供。已有 essay 值（包括零）原样保留；缺失词使用繁体同体系构词参照与编辑判断形成的分档初始估值，并非语料实测频次。原有百分比权重及固定零权重例外保留。精确修改、逐词依据与来源锁见 metadata/frequency-policy-20261216/。这次更新未完成实际输入排序验收。

本次新增词频在原评估值基础上，按用户要求统一乘以 10，最终档位为 200、500、1,000、2,000、5,000。原评估依据和调整前后值均保留，既有 essay 记录不参与此次调整。

# 运行文件命名调整

当前配套词频文件改名为 wahoo_traditional_essay.txt，内容哈希不变；字典头显式指定对应 vocabulary，正文及来源行号保持不变。历史来源锁中的 essay.txt 继续表示历史文件名，命名修改记录见 metadata/runtime-names-20261216.json。

## 含数字词条的收录范围

依用户决定，正式词库及配套词频表不收录文本含阿拉伯数字的词条，包含纯数字、中文数字混合、字母数字混合及全角数字。精确删除记录与原值见 metadata/numeric-text-exclusions-20261216/；历史收录、来源和修正记录保持原状，历史行号对应当时锁定快照，当前行号以逐条来源表为准。

## 特定读音调整

按用户批准的优化计划，将已确认有效的“絛 tiao”读音权重由 `0%` 改为留空，沿用现有基础词频，不新增读音比例；其他读音及词频保持原值。精确修改见 metadata/tiao-reading-20261216.json。

## 基础词频校准

在保留历史分档估值及乘十记录的基础上，对三檢視、思維樹、控件設計、去抖、概似、識讀、資恐、大字級的基础词频逐条调整，优先保留选定通用表达的候选位置。新值属于有排序依据的编辑估值，不是实测语料频次。词形、拼音与主词库权重字段保持不变；精确前后值与来源文件修正见 metadata/frequency-calibration-20261216.json。历史章节描述的是各阶段当时状态。

## 新增词读音修正

将“似然”的 shi ran 改为 si ran，“對數似然”的 dui shu shi ran 改为 dui shu si ran。保留两词原有基础词频及空权重字段，原始批次记录保留，精确修正见 metadata/likelihood-reading-20261216.json。

## 单字源字形恢复

对原朙月的义 cha、奋 ben/gang、机 wei、胜 qing/xing六条记录，恢复其罕见读音对应的原字形，撤回先前逐字转换；拼音及原权重保留，不向原字形转移基础词频。常用義 yi、奮 fen、機 ji、勝 sheng保留。精确来源与前后值见 metadata/source-character-restoration-20261216.json。

## 英文与中英混合词加载分流

完整主表保留全部原始编码及来源。发布构建按 metadata/mixed-code-routing-20261220.json 将英文与中英混合词输出到 wahoo_traditional_mixed.dict.yaml，由独立拼音翻译器及 prism 加载，避免单字母编码进入中文拼音音节表；不删除词条，不改写读音或基础词频。中文运行时表用空行保留其余记录的来源行号，混合表行号由该精确元数据关联。两表属于同一繁体基线，不应合并导入同一字典。

朙月第 7998 行的「关 xiao」恢复为来源字形，保留「關 guan」，不转移词频。精确前后值见 metadata/source-character-restoration-20261217.json。

## 繁体同音候选校准

对照本库原有表达及相关词组，仅调整好衰、鬼咁、唔識死、溫拿、詞元、優才、書簿、訂閲制、訂閲、説話人、掛鈎的基础词频。保留全部原词形、拼音、字典权重以及历史估值和倍率；新值为编辑估值，不是语料计数。逐词依据与精确前后值见 metadata/frequency-calibration-20261217.json。

## 经授权补入简体英文与混合词

2026年12月20日按用户明确要求，将简体原279条豆包英文／混合补充词用OpenCC s2t转换为繁体，保留136条已有词的词形与编码，补入其余143条。新增词的英文编码按繁体约定逐字母分隔，中文读音继承来源。基础词频仅写入 wahoo_traditional_essay.txt，与当前简体对应值一致，保留其历史来源及编辑估值属性，不作为新实测频次。原始词表来源、转换、编码调整及词频依据见 metadata/mixed-admission-from-simplified-20261220/。这批记录是独立补充，不属于朙月或雾凇上游原始记录。此前分流清单保留，当前406条混合词的加载清单见 metadata/mixed-code-routing-20261220.json；所有既有许可与署名保留。

2026年12月20日按用户要求追加符号 →、←，编码均为 `jian tou`，主表权重留空；基础词频分别为 1500、1400，属于本体系编辑估值，并非语料实测频次。精确新增记录、词频依据及修改前后哈希见 `metadata/arrow-admission-20261220.json`；混合词分流清单更新为 `metadata/mixed-code-routing-arrows-20261220.json`，原分流记录保持不变。

2026年12月20日按用户明确要求，删除「籲 a」「確 jiao」「臺 si」「業 qiu」四条读音及其权重字段，同时删除四字共用基础词频820、1695、11268、6408。其他读音及原权重字段保留，四字基础词频明确缺失，不补默认值；不恢复原字形。精确来源与可逆删除记录见 `metadata/user-reading-frequency-removal-20261220.json`，当前混合词分流使用 `metadata/mixed-code-routing-user-removal-20261220.json`。

2026年12月20日依用户审核表，精确替换23条读音的18种字形，当前拼音与百分比权重不变；不对其他读音及词语作全局替换，也不转移基础词频。新字形基础词频维持缺失，未填零或默认值。此前删除的四条读音与四字基础词频保持删除。精确记录见 `metadata/user-character-replacement-20261220.json`，当前混合词分流见 `metadata/mixed-code-routing-character-replacement-20261220.json`。

2026年12月20日按用户百分比审核表处理现存49条读音：20条调整百分比、21条清空百分比、8条现值不变。词形、编码及基础词频不变，先前删除的四条读音未重新收录。精确修订见 `metadata/user-percentage-update-20261220.json`，当前分流见 `metadata/mixed-code-routing-percentage-update-20261220.json`。

2026年12月20日按用户补充表清空「業 ye」「臺 tai」「籲 yu」「確 que」四条百分比字段，保留读音；基础词频及此前删除读音不恢复。精确修订见 `metadata/user-four-percent-clear-20261220.json`，当前分流见 `metadata/mixed-code-routing-four-percent-clear-20261220.json`。

2026年12月21日按用户表格审核26条读音百分比，23条更新、3条原值相同；另按用户直接指令新增「徵 cheng 1.00%」，原有「徵 zheng」「徵 zhi」分别按表设为95.00%、4.00%。基础词频不变，来源为用户指定修订。精确记录见 `metadata/user-reading-update-20261221.json`，当前分流见 `metadata/mixed-code-routing-reading-update-20261221.json`。

2026年12月21日按用户明确指定，将第7300行「余 tu 0.02%」改为「余 xu 0.02%」，第7301行「余 xu 99.98%」改为「余 yu 99.98%」。仅修正读音，字形、百分比、基础词频不变。精确修订见 `metadata/user-yu-reading-fix-20261221.json`，当前分流见 `metadata/mixed-code-routing-yu-reading-fix-20261221.json`。

2026年12月21日按词库优化计划，为既有词频词「開始 kai shi」「專業 zhuan ye」「企業 qi ye」「于丹 yu dan」「新余 xin yu」在主表显式指定整词编码，权重字段留空，沿用各词现有基础词频。读音参照固定朙月基线同词编码，经编辑判断明确到整词；不改动单字字形、读音、百分比及基础词频。精确来源与可逆追加记录见 `metadata/explicit-word-readings-20261221.json`，当前分流见 `metadata/mixed-code-routing-explicit-words-20261221.json`。

2026年12月21日依据教育部《重編國語辭典修訂本》完全同词形的检索列表拼音，为天台、淳于等19个已有词频词补入显式整词编码。主表权重留空，基础值不变，其中「劉阮上天台」原值0继续保留；不改动单字字形、读音和百分比。各词原拼音、官方检索及词条地址、检索快照指纹、既有词形来源及可逆追加记录见 `metadata/official-word-readings-20261221.json`。列表拼音不表示穷尽各义项或地区读音。当前混合词分流见 `metadata/mixed-code-routing-official-words-20261221.json`。

2026年12月21日依据教育部《重編國語辭典修訂本》同词形检索列表拼音，为公里、游泳、批准、皇后等74个已有词频但未编入的词补入75条显式整词编码。「辟邪」保留bi xie、pi xie两音，不编造读音比例；全部新增行权重留空，原基础词频及单字记录不变。逐条既有词形来源、整词拼音事实、官方地址、页面指纹和可逆追加记录见 `metadata/missing-word-readings-20261221.json`。完整页面不作为公开构建依赖，未复制辞典释义；上述拼音依据不表示穷尽所有地域或义项读音。当前混合词分流见 `metadata/mixed-code-routing-missing-words-20261221.json`。

2026年12月21日按用户明确修订，将「膻 tan 100.00%」改为「膻 shan 100.00%」；dan 0.00%及基础词频文件不变。精确前后记录见 `metadata/user-shan-reading-fix-20261221.json`，当前分流清单为 `metadata/mixed-code-routing-shan-reading-20261221.json`。

## v0.10.0 显式主表等价精简

本次将6,554条可等价生成的读音记录移出显式主表，保留68,750条记录及全部445,187条基础词频。原词形、读音、特定读音权重和来源归属保留，完整原记录及当前行号映射位于 `metadata/equivalent-compaction-20261221/records.tsv.gz`，同目录来源锁固定精简前后文件，公开工具支持精确还原。

历史 `provenance.tsv` 的 `output_line` 对应精简前主表，须通过映射的 `parent_line/current_line` 定位当前记录；`changes.json`、`review_changes.json`与词频来源保持原字节。406条混合词继续显式维护，当前分流清单为 `metadata/mixed-code-routing-compaction-20261221.json`。源码精简不改变许可，也不减少编译后的收录范围。
