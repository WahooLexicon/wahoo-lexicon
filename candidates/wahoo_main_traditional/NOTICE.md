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
