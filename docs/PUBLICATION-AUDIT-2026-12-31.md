# CARDVAULT Publication Hygiene and Validation Audit

**Date:** 2026-12-31  
**Source archive SHA-256:** `f56a0eba628eccc149a082d073ce87bc94ba8ffdc91627788b62c3c39dfedff7`  
**Prepared repository snapshot:** application version 0.3.1, reported schema version 4.

## Scope

This audit covers the uploaded `cardvault.zip`, the sanitized source snapshot prepared for a private GitHub repository, and the verification that could be performed in the available Linux environment. It does not claim that the live Windows working tree is synchronized with the archive.

## Publication hygiene findings

The uploaded archive contained generated and local-only material alongside source, including `.git` internals, `.venv`, `node_modules`, `.pytest_cache`, Python bytecode, `frontend/dist`, runtime PID state, a maintenance-backup directory, a duplicated `files/` patch payload and a local BlackForge registration file. These were excluded from the publication snapshot. The one-off `Apply-CARDVAULT-Sanitation.ps1` was also excluded because its payload directory was excluded and the sanitation changes are already reflected in the source files.

The publication snapshot retains application source, tests, SQL schema and migrations, declared dependency manifests, Windows scripts, BlackForge project metadata (without local registration state), project documentation and audit records. `.env.example` is retained as a safe template; actual `.env` and `.env.*` files are excluded. The snapshot contains no SQLite database, database backup, log, PID file, compiled Python bytecode, dependency installation tree or generated frontend build.

The repository visibility is intended to be **private**. Private visibility is not a substitute for excluding credentials or user-owned collection data.

## Verification performed during publication preparation

| Check | Result |
|---|---|
| Source ZIP CRC integrity (`ZipFile.testzip`) | PASS |
| Sanitized package ZIP CRC integrity | PASS |
| Forbidden local/generated path scan | PASS |
| API suite against isolated temporary databases | **31 passed** |
| Python `compileall` for API, tests and catalogue import CLI | PASS |
| JSON parsing for package, TypeScript configs, BlackForge manifest and publication manifest | PASS |
| Frontend production build | NOT RUN |
| Windows PowerShell scripts | NOT RUN; Windows/PowerShell execution required |
| Live catalogue download/import | NOT RUN |
| Remote GitHub repository creation and push | NOT PERFORMED |

The 31 API tests were executed in an isolated copy of the sanitized package using the available Python environment. No active collection database was opened or modified.

## Publication boundary

The source snapshot is prepared, but no remote repository has been created or populated as of this audit. The GitHub account connection was verified as `NeCroLosT`; the connected GitHub integration can inspect and write repository contents but does not expose a repository-creation operation. `Publish-CARDVAULT-GitHub.ps1` performs the remaining work through GitHub CLI after the user runs it on Windows and completes browser sign-in if required. It clones the existing local CARDVAULT Git repository into a temporary staging area, overlays the current sanitized working tree and shared governance documents, preserves the existing Git commit history, creates the new remote as private and verifies the pushed commit. It never writes to the original `G:` project folder and refuses to reuse an existing remote repository.

## Limitations

- The supplied archive is a project snapshot, not a live synchronization channel to the local Windows directory.
- The publisher is designed to preserve the local repository history by cloning the local `.git` data into a temporary staging directory before applying the sanitized working-tree contents.
- The original Windows project folder and its `.git` metadata are not modified by the publication script.
- Frontend build, Windows script behavior, full source-catalogue import and production readiness remain unverified.


## Post-audit publication addendum (2026-12-31)

The `Remote GitHub repository creation and push` row above records the state at the time this audit was prepared. Afterward, the initial publication was completed successfully. The private repository `NeCroLosT/cardvault` was created and verified on GitHub. Its default branch is `main`, pointing to commit `0c979678ff180b0dddbdd81355c105356c07c5be`, whose parent is the preserved baseline `5a227f9a856814ca73e70e318a54ae18358c1ff6`. The publication script reported that the original `G:` working directory, its `.git` history and local database were not modified. Local synchronization remains pending and must be performed separately with a backup and explicit working-tree review.
