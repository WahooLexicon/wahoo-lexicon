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
