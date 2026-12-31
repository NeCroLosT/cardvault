# CARDVAULT Repository and Version Protocol

## Source of truth

The private GitHub repository `NeCroLosT/cardvault` is intended to be the canonical source for application code and versioned project documentation once its initial publication has been completed. The ChatGPT Project's shared source files are the concise coordination layer; they do not supersede the repository's actual code or commit history.

Until the repository exists and its initial commit is verified, the reviewed publication archive and its manifest are only a prepared snapshot. Do not describe them as a live remote repository.

## Required procedure before work

1. Confirm that GitHub access to `NeCroLosT/cardvault` is available.
2. Read repository metadata and identify the default branch.
3. Resolve the exact commit SHA at the branch being examined.
4. Read the relevant source files and shared project documents from that same commit.
5. Record the repository, branch, commit SHA and relevant document versions in the audit or handoff.
6. If repository access is unavailable, state that limitation and work only from explicitly identified supplied files. Never claim to have inspected the latest remote code.

## Version discipline

- Never infer that a local Windows working tree is synchronized with GitHub. Verify its Git status and commit locally before claiming equivalence.
- Do not use an old ZIP, previous audit or conversation summary as a substitute for checking the current branch.
- Distinguish verified source facts, historical reports, proposals and deductions.
- A commit SHA identifies the examined code snapshot. Record it in every substantive handoff.
- If a decision depends on newer code than the reviewed SHA, repeat the inspection first.

## Change discipline

- Work only within the assigned department's responsibility and the CARDVAULT repository.
- Preserve the separation between source, runtime files, user collection data, imported cache and backups.
- Do not commit credentials, `.env` files, local databases, personal collection exports, logs, PID files, generated dependencies or machine-local registration state.
- Never run destructive tests or migrations against the user's active collection database.
- Keep changes small, reviewable and covered by relevant tests.
- Update the relevant documentation and `docs/STATUS.md` when implementation or validation status changes.
- Handoffs must identify changed files, commit SHA, tests actually run, test results, data risks and outstanding work.

## Coordination

The `00 · Dirección general y coordinación` conversation is the operational authority for priorities, cross-department decisions and integration. Specialist departments execute autonomously within their remit and communicate changes and dependencies through shared documentation and explicit handoffs. The audit department remains responsible for audit and technical improvement, not general direction.

## Privacy and publication

The repository is private by design. Private visibility does not make it appropriate to publish user data or secrets. Any future change to repository visibility requires a separate security and licence review.
