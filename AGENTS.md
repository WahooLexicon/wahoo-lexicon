# Repository instructions

- All report files are local only. Never commit, push, or upload them to GitHub, including Release assets and workflow artifacts.
- Write new analysis, comparison, validation and progress reports under `reports/`, which is ignored by Git. Existing report files under `docs/` are also ignored; do not force-add them.
- Before committing, review staged files for reports regardless of filename or extension. Do not hide reports in manifests or rename them to bypass this rule.
- Source locks, licenses, attribution, per-record provenance and build manifests are required project metadata, not reports; keep these versionable. Store aggregate analytical statistics separately in local reports.
- Public documentation must not link to untracked local reports. CI must work without local reports and must not upload generated reports.
