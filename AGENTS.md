# Agent handoff — Quick Field Keys for RustGIS

Read this first, then `DEVELOPMENT.md` (build, test, package) and `README.md` (features and
limits). Everything needed to continue development is in this repository.

## What this is

A Rust/WebAssembly plugin for RustGIS written against the official `rustgis-plugin` SDK. It
navigates a designated vector layer and edits its attributes with typed presets, field locks,
SQL filtering, feature Undo and an explicit Save that writes the original source file. The
manifest declares `"minRustgisVersion": "0.7.0"` and the permissions `edit` and `files` only.

## Current release state (verified 2026-11-28)

| Item | Value |
|---|---|
| Version | 0.1.0 |
| Release | https://github.com/HaYanJongSeong/rustgis-quick-field-keys/releases/tag/v0.1.0 |
| Release asset | `quick-field-keys-0.1.0.rgplugin`, 181,805 bytes, SHA-256 `b20c22e05fc690f46eeb61d49ec322b1767933a5a4b832e8c5884e9e4ce27046` |
| Committed module | `plugin.wasm`, 483,604 bytes, SHA-256 `f9cb5610eba32de6485c63ce5c88fceff79b4883f79f3d2dc0e9f233d257e640` |
| Registry entry | `registry/quick-field-keys.json` in opengeos/rustgis-plugins — pull request #71 **merged** 2026-11-17 |
| Catalog | Listed as `quick-field-keys` 0.1.0 in `plugins.rustgis.app/registry.json`; package served from `packages.rustgis.app`, hash matches the release asset |
| Blocklist | Not listed |

A fresh clone rebuilds `plugin.wasm` to the same bytes as the committed file, so the build is
reproducible.

## What has been verified

- 26 unit tests, `cargo fmt --check`, native and wasm32 Clippy, release build.
- Six Python host suites against an installed RustGIS in isolated profiles: `auto_prepare`,
  `columns_cases`, `cli_smoke`, `publish_cases`, `undo_cases`, `polygon_cases` — all passing,
  including a real `host rollback after second field constraint failure` case.
- `tests/cli_smoke.py` was also run with `QFK_TEST_PLUGIN` set to the published `.rgplugin`, so
  the shipped package itself loads and works, not just the source tree.
- Windows desktop GUI: SQL refresh and navigation, keyboard editing, Undo restoring an original
  value, explicit Save writing the fixture on disk, light/dark at 1280×800 and 1440×900,
  focused-control and error-state screenshots.
- A fresh clone of `main` builds and runs the unit tests plus `polygon_cases` and `cli_smoke`
  with no `test-artifacts/` present.

## What has NOT been verified

Do not describe these as working:

- **No user acceptance testing.** The author has not tested the released plugin by hand.
- RustGIS on Linux, macOS, the web app or any version other than the Windows 0.7.0 used here.
- Layers other than GeoJSON and SHP fixtures, and more than 10,000 features per layer (the
  plugin refuses larger layers rather than degrading).
- QGIS feature parity: the trailing per-column lock icon is not implemented (separate checkbox
  form is the interim UI), and the QGIS-style expression editor is absent. A rejected simple
  condition dialog is deliberately removed and must not be re-added as a replacement.

## Open upstream requests

All posted by the plugin author on opengeos/RustGIS issue #2315; as of 2026-11-28 the issue is
still open with four author comments and no maintainer reply:

- compact panels and default shortcuts: #issuecomment-6937412904
- concrete SDK extension proposal: #issuecomment-6940232717
- connecting a real expression editor: #issuecomment-6941013235

Check the issue before designing around missing SDK features; do not assume a reply exists.

## Continuing development

1. `cargo test --locked`, Clippy, then the six suites in `DEVELOPMENT.md`. Reuse the existing
   `test-artifacts/` roots or let each suite create its own; do not delete user fixtures.
2. Change `src/`. `src/expression_builder.rs` is reference only (not registered, not compiled);
   `src/sql_builder*.rs` is test-only because the release uses host-side SQL.
3. Rebuild `plugin.wasm`, commit it, bump `version` in `plugin.json` **and** `Cargo.toml`.
4. Run `tests/cli_smoke.py` with `QFK_TEST_PLUGIN` pointing at the new package.
5. Publish a new release tag and open a new registry pull request with the new URL and hash.

## Rules for changes

- A published asset is immutable. Never overwrite a release asset or an existing registry
  entry's hash; publish a new version.
- Do not claim QGIS parity, and do not claim screenshots or tests prove anything they did not.
- No `unwrap`/`expect` in plugin code (denied by the lints in `Cargo.toml`); errors are
  user-facing strings that say what failed and what to do next.
- Save writes the layer's original source immediately, and an external write cannot be undone:
  keep the existing context and source-state checks around it.
- Feature Undo covers only this plugin's last edit group, is capped at 4,000 UTF-8 bytes, and
  is cleared by Save, a target change or a navigation rebuild. Presets, drafts and Undo history
  are session-only; only column names are persisted.
