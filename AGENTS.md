# Repository instructions

- All report files are local only. Never commit, push, or upload them to GitHub, including Release assets and workflow artifacts.
- Write new analysis, comparison, validation and progress reports under `reports/`, which is ignored by Git. Existing report files under `docs/` are also ignored; do not force-add them.
- Before committing, review staged files for reports regardless of filename or extension. Do not hide reports in manifests or rename them to bypass this rule.
- Source locks, licenses, attribution, per-record provenance and build manifests are required project metadata, not reports; keep these versionable. Store aggregate analytical statistics separately in local reports.
- Public documentation must not link to untracked local reports. Public builds must work without local development files or historical reports and must not upload generated reports.


## Independent dictionary baselines

- Luna Pinyin is the traditional-Chinese baseline; Rime Ice is the simplified-Chinese baseline.
- The simplified and traditional systems must remain separate in review, build outputs, and input-method loading profiles. Never produce a combined default dictionary or perform cross-system deduplication, weight merging, or replacement.
- A source entry containing traditional characters does not automatically belong to the traditional system. Preserve provenance and baseline membership; any proposed redistribution requires a separate explicit decision.
- Keep each baseline's original forms, pronunciations, weights and provenance. Do not replace one with the other, including through normalization, deduplication or automatic script conversion.
- Cross-baseline comparison is for review and linkage only. A same comparison key does not imply lexical equivalence or authorize an edit.
- Corrections must be scoped to exact source records and supported for that baseline's usage. Evidence about the other baseline alone is insufficient. Keep uncertain differences pending; never force agreement.
- These labels identify the baseline roles, not a guarantee that every source character is exclusively traditional or simplified, nor that all traditional usage is limited to Taiwan.


## Public source and local development boundary

- Publish editable dictionary sources, licenses, attribution, source locks, exact-record provenance and modification records, and the build support needed to reproduce public datasets and releases.
- Tests (`tests/`), GitHub workflow configurations (`.github/workflows/`), quality scanners (`tools/scan_quality.py`, `tools/scan_baselines.py`) and their scan rules (`quality/rules-v1.json`) are local-only. Do not commit, push, attach to Releases or upload them as artifacts. Preserve local copies when removing Git tracking.
- Do not classify files solely by directory or filename. `tools/analyze_candidates.py` is a shared parser and source-fetching dependency of public candidate builders; `tools/build_reviewed_trial.py` contains exact-record transformation logic and helpers used by the release builder. Keep them public while these dependencies or source-reproduction roles exist.
- Do not remove required source or generation/modification support merely to reduce visibility. Before moving a build dependency local, separate and retain the necessary public functionality and update its callers.
- The public release build must run from an export of tracked files only, without local tests, scanners, workflows, intermediate dictionaries or reports. Run local regression tests and compare release contents before publishing boundary changes.
- Keep batches 4, 5 and 6, reviewed working-copy duplicates and their local preparation tools ignored. Metadata already incorporated into the official main dictionary remains public and hash-locked; it is not an intermediate dictionary or a report.
- Public documentation must describe the public build accurately and must not link to local-only files or require internal tests/CI for a fresh checkout.
- Removing tracking affects future commits only. Do not rewrite old tags, history or published Release assets to implement this policy unless the user explicitly requests that separately.

- Keep public-scope policy text and policy links out of the main README.md. Maintain these rules in AGENTS.md and docs/public-source-policy.md; the main README focuses on dictionary usage, sources and build instructions.
