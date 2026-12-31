# Current State · Published Snapshot

**Application version:** 0.3.1  
**Reported database schema:** 4  
**Source archive SHA-256:** `f56a0eba628eccc149a082d073ce87bc94ba8ffdc91627788b62c3c39dfedff7`  
**Snapshot date:** 2026-12-31  
**Publication status:** published and verified in private GitHub repository `NeCroLosT/cardvault`, branch `main`, commit `0c979678ff180b0dddbdd81355c105356c07c5be`.

## Implemented

See `STATUS.md` for the supplied implementation inventory. The included sources describe a React/TypeScript/Vite frontend, local FastAPI API, SQLite schema/migrations, ygjson catalogue import and collection/storage workflows.

## Validation known from snapshot documentation

- 31 API tests passed in the isolated sanitation workspace per `SANITATION-REPORT-2026-12-31.md`.
- Python compile check passed in that workspace.
- Frontend production build and Windows-specific script validation remained pending in that report.
- Live full catalogue download/import was not performed in that environment, per `STATUS.md`.

These are reported historical results, not tests rerun by this publication preparation.

## Outstanding technical risks

See section 4 of `SANITATION-REPORT-2026-12-31.md`. In particular: collection pagination, authentication for any non-loopback client, health endpoint path disclosure, WAL setup behavior, frontend debounce/cancellation, demo-printing label state, dependency audit, Windows build/script verification and backup retention policy.

## Publication preparation checks (2026-12-31)

During preparation of the private GitHub publication snapshot, the API suite was rerun in an isolated copy: **31 passed**. Python `compileall` passed for API, tests and the catalogue import CLI. JSON parsing passed for the package manifest, TypeScript configuration files, BlackForge manifest and publication manifest. Both source and sanitized publication ZIP integrity checks passed, and the sanitized package scan found no database, backups, logs, PID state, compiled bytecode, dependency directories or local registration file.

The frontend production build and Windows PowerShell scripts were not run in this environment. No live catalogue download/import or active user database operation was performed. See `PUBLICATION-AUDIT-2026-12-31.md`.


## Remote publication result (2026-12-31)

The initial private GitHub publication completed successfully after this snapshot was prepared. Repository: `https://github.com/NeCroLosT/cardvault`. Visibility: private. Default branch: `main`. Published commit: `0c979678ff180b0dddbdd81355c105356c07c5be`, whose parent is the preserved baseline commit `5a227f9a856814ca73e70e318a54ae18358c1ff6`. GitHub API read-back confirmed the repository visibility, default branch, branch head and commit ancestry. The original Windows working directory and its `.git` metadata were not modified by the publisher. Local synchronization remains a separate controlled step; do not assume the Windows working tree is synchronized with the remote.
