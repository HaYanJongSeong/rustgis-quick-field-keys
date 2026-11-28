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

## Product requirements (from the user — do not renegotiate)

- The panel is the primary surface. Its order is: target layer → sort/filter and selection scope →
  navigation → zoom → editing → attributes.
- No per-preset Apply buttons. Presets are applied by their commands and number shortcuts.
- Filtering is applied by the single `↻` button, not a long "Apply filter / reload" control.
- Shown columns are chosen with the eye-icon chooser. Hiding a column must not change its values,
  preset assignments or locks.
- Save writes the designated layer's original file immediately, with no confirmation dialog. It is
  not project Save, and a fake project-level Undo is not an acceptable substitute.
- Do not emphasise autosave. The panel states only that changes reach the original file when
  Save is pressed.
- The requested lock UI is QGIS's trailing per-column lock icon. The SDK cannot draw one yet, so
  separate lock checkboxes are an interim, documented substitute. Never claim parity.
- The user **rejected** a simple field/operator/value condition dialog. The goal is a QGIS-style
  expression editor (editing box, field/value list, function list, help, validation). Until the SDK
  supports it, direct SQL plus `↻` stays. Do not reintroduce a simplified dialog.
- Choosing the layer in the panel prepares it automatically. There is no Hold/Capture step, and the
  active layer stays independent of the edit target.

## Verification environment

- Verified on Windows against the installed RustGIS 0.7.0 desktop and the `rustgis-cli.exe` in the
  same installation. Other versions and other operating systems are unverified.
- The suites find the CLI at `C:/Program Files/RustGIS/rustgis-cli.exe`; `QFK_CLI` overrides it,
  so another install path or platform needs no source edit.
- `tests/gui/observe.ps1` is the read-only UI Automation helper now kept in this repository. It
  prints every control of a running window (name, type, id, enabled, off-screen, bounds) and does
  not click or type. `tests/gui/README.md` lists the eight checks a release must establish.
  The 0.1.0 checks used an earlier throwaway version of that helper; the committed one has been
  syntax-checked and its "no window" path exercised, but not yet a full release pass. Say so.
- To repeat one: use a scratch profile and the property template in
  `tests/fixtures/columns-properties.geojson` to build a layer with at least eight polygon features
  carrying `note`, `rank`, `status` and `uid`. Then check panel order, `↻` filtering, keyboard
  editing, Undo, Save actually rewriting the file, the column chooser, and light and dark layouts at
  1280×800 and 1440×900. A screenshot proves only what is visible in it.

## Acceptance criteria (what counts as passing)

A change is acceptable only when all of these hold. Anything not checked stays unclaimed.

1. `cargo fmt --check`, `cargo test`, native Clippy, wasm32 Clippy and a release build all pass.
2. All six host suites pass, or the change is documented as not touching what they cover.
3. `tools/check_release.py <package>` prints `RESULT OK`, and with `--registry-scripts` it reports
   `registry checks 0 problem(s)`.
4. A rebuilt `plugin.wasm` from a clean clone is byte-identical to the committed one.
5. The packaged module loads in the installed host and at least runs `state` and one navigation
   command against a scratch profile.
6. For UI changes: the panel order, `↻`, keyboard editing, Undo, Save rewriting the file, and the
   column chooser are each observed once at 1280×800 and once at 1440×900, in light and dark.
7. Performance: the plugin refuses layers with more than 10,000 features instead of degrading;
   do not claim speed on larger data without measuring it.

Not acceptable as evidence: a manifest entry, a screenshot of a static state, an earlier build's
result, or "it compiled".

## Withdrawing a bad release

Published assets and merged registry entries are immutable. To handle a defect:

1. Do not edit or replace the asset or the registry hash.
2. Fix the code, bump the version in `plugin.json` and `Cargo.toml`, and publish a new release.
3. Open a new registry pull request with the new URL and hash. The registry accepts one entry per
   plugin id, so the newer version supersedes the older one.
4. If the old version must be stopped rather than superseded (for example it corrupts source
   files), ask the registry maintainers to add it to `blocklist.json` in opengeos/rustgis-plugins
   — a blocklist entry names the plugin or one package. This is a maintainer action, not something
   the plugin repository can do alone.
5. Record the reason in `CHANGELOG`-style notes on the new release so users see why they must update.

## Toolchain used for the 0.1.0 verification

`cargo 1.99.1`, `rustc 1.99.1`, `clippy 0.1.99`, Python 3.14.6, Windows, installed RustGIS 0.7.0.
Other toolchain versions are untested; pin a newer one only after re-running everything.

## Verifying a published asset

The release record `release/<version>.json` holds the published archive's SHA-256 and every
entry's bytes, plus the release commit. It is the authority for "is this asset the one we
published", because archive bytes cannot be rebuilt exactly (timestamps, and line endings that
followed the build checkout).

```sh
git fetch --tags
curl -LO https://github.com/HaYanJongSeong/rustgis-quick-field-keys/releases/download/v0.1.0/quick-field-keys-0.1.0.rgplugin
python -B tools/check_release.py --asset quick-field-keys-0.1.0.rgplugin
```

That prints `RESULT OK` only when the archive hash, the entry list and every entry match the
record. Add `--record 0.1.0` to check an older release after a version bump.

To rebuild instead, check out the release commit and copy the tool there, because `tools/` was
committed after the 0.1.0 tag:

```sh
git worktree add --detach /tmp/rel v0.1.0
cp -r tools /tmp/rel/
(cd /tmp/rel && python -B tools/package.py /tmp/rebuilt.rgplugin)
python -B tools/check_release.py --asset /tmp/rebuilt.rgplugin --record 0.1.0 --allow-rebuild
```

`--allow-rebuild` reports the archive hash and size as notes and still fails on any entry content
that differs. Measured on 2026-11-28: `RESULT OK` with line-ending notes only. A rebuild of the
current `main` is not expected to match, because the README changed after the release.

A new release must add its own `release/<version>.json`; copy the shape of the existing one and
fill it from the archive you actually publish.

## Checking the published state

```sh
rustgis-cli plugins browse                       # should list quick-field-keys 0.1.0
RUSTGIS_PLUGINS_DIR=/tmp/qfk-check \
  rustgis-cli plugins get quick-field-keys       # installs into an isolated folder
```

The registry entry is `registry/quick-field-keys.json` in opengeos/rustgis-plugins. A merged entry
is not proof of a working install: verify the download and its hash. Installing from the registry
was verified on 2026-11-28 — browse listed it, `plugins get` installed
`quick-field-keys.rgplugin` and `plugins` listed it.

## Continuing development

1. `cargo test --locked`, Clippy, then the six suites in `DEVELOPMENT.md`. Reuse the existing
   `test-artifacts/` roots or let each suite create its own; do not delete user fixtures.
2. Change `src/`. `src/expression_builder.rs` is reference only (not registered, not compiled);
   `src/sql_builder*.rs` is test-only because the release uses host-side SQL.
3. Rebuild `plugin.wasm`, commit it, bump `version` in `plugin.json` **and** `Cargo.toml`.
4. Run `tests/cli_smoke.py` with `QFK_TEST_PLUGIN` pointing at the new package.
5. Package and check with `python -B tools/package.py` and
   `python -B tools/check_release.py <package> --registry-scripts <clone>/scripts`.
6. Publish a new release tag and open a new registry pull request with the new URL and hash.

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

## 자동 검사(CI)

워크플로 파일은 GitHub 토큰에 `workflow` 스코프가 있어야 푸시된다. 현재 토큰에는 없으므로 CI를
쓰지 않고, 위 명령들을 손으로 돌린다. CI를 켜려면 `gh auth refresh -s workflow`로 스코프를
추가한 뒤 `.github/workflows/`에 같은 단계를 넣는다. 호스트 시험(RustGIS 설치·QGIS)은 CI에서
돌릴 수 없으므로 어차피 수동 게이트다.
