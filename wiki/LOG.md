# Evidence log
## 2026-12-18 — baseline
Release v1.0.13 and installer-release both resolve to 33783436af3ed8be1eb3db61a2324a2eb8e6b4d3.
Actions regression run 50103046753: job 154479464992: 2682 Python passed, 37 skipped, 82 warnings; 122 JS passed, zero failed. Job 154479465932: 36 passed, 3 warnings (real PP-OCRv4 model on frozen fixtures, not independent live gameplay).
Installer run 50104675651, job 154485252158: successful freeze, self-test, installed-style startup alive=True health=True, installer build and release. This is not a clean installation/update or live match test.
Development log 17 Dec: older Shaco field build 2d351f0 had 41–64s unread offers and a 201s stuck window; fixes subsequently added, live retest pending.
Owner requested 16 deep audits and phased optimization plans, GitHub only. Documentation branch docs/quality-audit-wiki created from release commit to avoid changing main or publishing a release. No new Actions run claimed yet.
