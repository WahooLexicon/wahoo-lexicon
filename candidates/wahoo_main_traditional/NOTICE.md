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
