# BlackForge Integration Contract

## What the integration does

CARDVAULT is an independent external project registered with BlackForge under the stable ID `cardvault`. The project supplies:

- `blackforge/manifest.json`: machine-readable project identity, agent permissions intent, paths and commands.
- `AGENTS.md`: repository-wide working instructions.
- `blackforge/PROJECT_CONTEXT.md`: domain mission, architecture, access boundaries and current priorities.
- `blackforge/tasks/`: project-scoped work queue.
- `Install-CARDVAULT.ps1`: safe, idempotent project registration in the BlackForge registry.
- `GET /api/blackforge/context`: read-only project manifest for a future BlackForge adapter.

## Registry mapping

The installer adds a record compatible with the documented BlackForge project registry:

- `id`: `cardvault`
- `name`: `CARDVAULT`
- `path`: actual install path, default `G:\\workspaces\\Projects\\cardvault`
- `kind`: `application`
- `status`: `active`
- `vcs`: `git` if a repository was initialized, otherwise `none`
- `runtime`: Python, TypeScript, Node.js, npm, FastAPI, SQLite, Vite
- `memory.path`: `projects/cardvault`
- `access`: `read=true`, `write=true`, `execute=true`

BlackForge's current registry documentation explicitly says the access flags are declarations only. Actual OS/process sandbox enforcement must be implemented by BlackForge before these fields can be treated as technical isolation.

## Installation behavior

The installer copies the project into the external Projects root, keeps user data outside the repository, and then appends the project record to `workspace/registry/projects.json` without replacing other records. If a CARDVAULT directory already exists at the target, it does not overwrite that directory; it continues with registration checks so a previously skipped registration can be completed safely. If the registry is missing or the same ID points elsewhere, registration stops with a clear message. It does not edit BlackForge Core, agent code, global config or any existing project.

## Runtime status

The current CARDVAULT build does **not** have a live connection to BlackForge Core. Compatibility and registration support are present; live project discovery/agent orchestration depend on BlackForge's project manager and registry consumer being fully operational.
