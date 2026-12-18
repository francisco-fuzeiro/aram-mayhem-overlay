# ARAM Oracle knowledge base
Owner mandate 2026-12-18: GitHub-only work; preserve full audit evidence and phased optimization plans for all 16 areas after each audit. This is a versioned, Karpathy-style wiki inside the repository, not the separate GitHub Wiki service.
Baseline: v1.0.13 / 33783436af3ed8be1eb3db61a2324a2eb8e6b4d3. No product code changes.
- [Feature map](FEATURES.md)
- [Audit index and phased plans](AUDITS.md)
- [Evidence and history](LOG.md)
## Maintenance protocol
Read AGENTS.md and this index before work. Preserve original evidence and prior decisions; distinguish observed, inferred, proposed, approved and verified. Each audit must record exact commit, source paths/lines, test commands, Actions run IDs, findings, limitations, phased tasks and acceptance gates. Append history rather than silently replacing findings. Update feature map with implementation, automated test and real-game validation separately. Never mark a task verified from a plan or green unrelated CI. No local execution; use GitHub Actions for executable evidence. Never publish personal logs or screenshots. Do not merge or release without explicit approval.
