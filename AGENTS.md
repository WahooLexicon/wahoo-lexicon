# Repository instructions

- All report files are local only. Never commit, push, or upload them to GitHub, including Release assets and workflow artifacts.
- Write new analysis, comparison, validation and progress reports under `reports/`, which is ignored by Git. Existing report files under `docs/` are also ignored; do not force-add them.
- Before committing, review staged files for reports regardless of filename or extension. Do not hide reports in manifests or rename them to bypass this rule.
- Source locks, licenses, attribution, per-record provenance and build manifests are required project metadata, not reports; keep these versionable. Store aggregate analytical statistics separately in local reports.
- Public documentation must not link to untracked local reports. CI must work without local reports and must not upload generated reports.


## Independent dictionary baselines

- Luna Pinyin is the traditional-Chinese baseline; Rime Ice is the simplified-Chinese baseline.
- The simplified and traditional systems must remain separate in review, build outputs, and input-method loading profiles. Never produce a combined default dictionary or perform cross-system deduplication, weight merging, or replacement.
- A source entry containing traditional characters does not automatically belong to the traditional system. Preserve provenance and baseline membership; any proposed redistribution requires a separate explicit decision.
- Keep each baseline's original forms, pronunciations, weights and provenance. Do not replace one with the other, including through normalization, deduplication or automatic script conversion.
- Cross-baseline comparison is for review and linkage only. A same comparison key does not imply lexical equivalence or authorize an edit.
- Corrections must be scoped to exact source records and supported for that baseline's usage. Evidence about the other baseline alone is insufficient. Keep uncertain differences pending; never force agreement.
- These labels identify the baseline roles, not a guarantee that every source character is exclusively traditional or simplified, nor that all traditional usage is limited to Taiwan.
