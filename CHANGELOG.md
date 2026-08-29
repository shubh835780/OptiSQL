# Changelog

All notable changes to the OptiSQL project and its VS Code extension are
documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

## [0.1.3] - 2026-08-29

### Added
- **Published to the Microsoft VS Code Marketplace** as
  `shubh835780.optisql-tuner`. The machine `name` was renamed to
  `optisql-tuner` (the plain `optisql` name is already reserved on the Microsoft
  Marketplace by another publisher) and display name set to `OptiSQL Tuner` to
  avoid a display-name collision. Open VSX remains `shubh835780.optisql`.

## [0.1.2] - 2026-08-29

### Added
- **Signed build integrity** for the bundled Python agent runtime. Every build
  ships an Ed25519-signed manifest (`agent/integrity.json`) over the agent
  files; on activation the extension re-hashes and verifies against the
  publisher's pinned public key. Tampered, repackaged or impersonated builds are
  detected and the agent refuses to run; unsigned dev builds are warned but
  allowed. Adds `src/integrity.ts`, `scripts/sign-agent.mjs` and an npm `sign`
  script (`package` now signs automatically).

## [0.1.1] - 2026-08-29

### Added
- `author` field on the VS Code extension manifest so the marketplace listing
  shows **Shubham Singh** as the author.

## [0.1.0] - 2026-08-29

### Added
- Initial release of the OptiSQL **SQL performance-tuning AI agent**.
- Two agent implementations: direct Anthropic Messages API (`agent.py`) and LangChain (`agent_langchain.py`).
- Safe database layer (`db.py`): read-only by default, index creation only on a copy.
- Tool guardrails (`tools.py`) that refuse `DROP` / `DELETE` / `UPDATE` / `INSERT` / `ALTER`.
- Synthetic 1M-row demo database generator (`make_data.py`).
- Streamlit web UI (`app.py`).
- "What I changed, explained simply" section in every agent report.
- **VS Code extension** (`vscode-extension/`):
  - Webview report panel with query input, backend selector and live progress.
  - Editor context menu for tuning selected SQL.
  - Activity-bar tree view with example slow queries.
  - GitHub Copilot integration: `/optisql` slash command and a language model tool.
  - First-run Python venv bootstrap — no manual `pip` for users.
  - Secure API key storage via VS Code secret storage.
- GitHub Actions workflow to package the `.vsix` and publish to Open VSX / Releases.
- Marketing images under `assets/` and a generator (`make_images.py`).

### Fixed
- `make_data.py`: `fake.date()` now coerced with `str()` (newer Faker returns a string, not a `date`).
- `make_data.py` / `db.py`: read `OPTISQL_DB_PATH` / `OPTISQL_COPY_PATH` so the agent can run from any directory.
- `agent.py`: importable from an arbitrary working directory (`sys.path` insert).
- `db.py`: index-creation message now uses the real copy filename.
- `make_avatar.py` / icon generation for brand-matched profile and extension images.

[Unreleased]: https://github.com/shubh835780/OptiSQL/compare/v0.1.3...HEAD
[0.1.3]: https://github.com/shubh835780/OptiSQL/releases/tag/v0.1.3
[0.1.2]: https://github.com/shubh835780/OptiSQL/releases/tag/v0.1.2
[0.1.1]: https://github.com/shubh835780/OptiSQL/releases/tag/v0.1.1
[0.1.0]: https://github.com/shubh835780/OptiSQL/releases/tag/v0.1.0
