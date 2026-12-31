# CARDVAULT 0.3.1 Validation Record

Date: 2026-12-30

## Completed in the development container

- API suite: **28 passed** against temporary, isolated SQLite databases.
- Python compile check passed for API, tests and the catalogue import CLI.
- JSON parsing passed for `package.json` and the BlackForge project manifest.
- The new download path was tested with mocked GitHub responses, including manifest parsing, streamed asset writes, SHA-256 verification, user-visible progress messages and reuse of checksum-verified cached assets.
- Existing schema and importer fixture coverage remains green.

## Not performed here

- No complete live GitHub release download or full production catalogue import was run in this validation.
- A full Vite production build was not rerun in this patch environment because the local Vite executable was unavailable. The only frontend change is the displayed version string. Run the existing Windows `Test-CARDVAULT.ps1` command after applying the patch.

## Expected behaviour

The importer reports manifest access, each asset, advertised file size when available, downloaded megabytes/percentage, checksum verification, cache reuse and retry messages. Each dataset download has a 45-second socket timeout and up to three attempts. A partial `.part` file is never accepted as a cache file. The database import begins only after all three assets pass checksum and release metadata validation.
