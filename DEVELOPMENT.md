# Developing Quick Field Keys

Everything needed to build, test and package this plugin is in this repository, except
the runtime-only items listed under **Not in git**. A fresh clone is enough to work
without the original author's machine.

## Requirements

- Rust with the `wasm32-unknown-unknown` target: `rustup target add wasm32-unknown-unknown`
- RustGIS 0.7.0 or newer installed (the manifest declares `"minRustgisVersion": "0.7.0"`).
  The suites look for `C:/Program Files/RustGIS/rustgis-cli.exe`. Set `QFK_CLI` to use another
  install path or platform, for example `QFK_CLI=/opt/rustgis/rustgis-cli`.
- Python 3.11+ for the Python suites (standard library only).

## Build

```sh
cargo fmt --all -- --check
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
cargo clippy --locked --target wasm32-unknown-unknown -- -D warnings
cargo build --locked --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/rustgis_quick_field_keys.wasm plugin.wasm
```

`plugin.wasm` is committed because the registry entry and the release asset are
hash-pinned. Rebuild and commit it whenever `src/` or `plugin.json` changes, then bump
`version` in `plugin.json` and `Cargo.toml`: the registry refuses a changed plugin that
keeps its old version.

The `rustgis-plugin` SDK is pinned to a git revision in `Cargo.toml`. Changing that pin is a
deliberate act: re-run every suite below and record the new WASM hash.

## Test

Unit tests and Clippy cover the plugin logic. The Python suites run the real plugin inside an
installed RustGIS through `rustgis-cli` and cover host behaviour unit tests cannot reach.

```sh
python -B tests/auto_prepare.py      # automatic layer preparation
python -B tests/columns_cases.py     # displayed-column choices
python -B tests/cli_smoke.py         # main end-to-end host suite
python -B tests/publish_cases.py     # explicit source Save
python -B tests/undo_cases.py        # feature Undo
python -B tests/polygon_cases.py     # polygon end-to-end, SQL, Save
```

Each suite creates its own directory under `test-artifacts/` (git-ignored) and reuses it on
later runs, so runs do not pile up profiles. `QFK_TEST_ROOT` chooses that directory, and
`QFK_TEST_PLUGIN` tests a `.rgplugin` package instead of the source tree:

```sh
QFK_TEST_PLUGIN=quick-field-keys-0.1.0.rgplugin QFK_TEST_ROOT=test-artifacts/local \
  python -B tests/cli_smoke.py
```

`tests/polygon_cases.py` needs a property template. It uses
`test-artifacts/gui-columns-apply/qfk-ui-fixture.geojson` when that exists and otherwise
falls back to the committed `tests/fixtures/columns-properties.geojson`, so a fresh clone
needs no setup. The template supplies only the `note`, `rank`, `status` and `uid` property
values; the suite writes its own geometries.

## Package and release

A package is a plain zip with fixed entry order and timestamps, so the same inputs give the
same bytes. `tools/package.py` does this; the equivalent snippet is:

```python
import io, zipfile
from pathlib import Path

files = [(n, Path(n).read_bytes()) for n in
         ["plugin.json", "plugin.wasm", "README.md", "LICENSE", "LICENSE.FeatureNavEd"]]
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, data in files:
        info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, data, compresslevel=9)
Path("quick-field-keys-0.1.0.rgplugin").write_bytes(buf.getvalue())
```

Then hash it and validate it against the registry's own checks:

```sh
python -B tools/package.py                      # writes quick-field-keys-<version>.rgplugin
python -B tools/check_release.py quick-field-keys-0.1.0.rgplugin
git clone https://github.com/opengeos/rustgis-plugins
python -B tools/check_release.py quick-field-keys-0.1.0.rgplugin --registry-scripts rustgis-plugins/scripts
```

Package bytes follow the working tree's line endings: a clone with `core.autocrlf=true` writes
CRLF into the archive, a checkout with `false` writes LF, and the same commit therefore gives
different bytes and hashes. Measured on `plugin.json` and `LICENSE`. The published asset is built
once from one tree and never rebuilt. To compare a rebuild, compare entry contents against the
working tree — `tools/check_release.py` does exactly that — rather than comparing ZIP hashes.
`plugin.wasm` is unaffected and stays byte-identical.

Verify the published asset against the record instead of rebuilding it:

```sh
python -B tools/check_release.py --asset quick-field-keys-0.1.0.rgplugin            # current version
python -B tools/check_release.py --asset old.rgplugin --record 0.1.0               # an older release
python -B tools/check_release.py --asset rebuilt.rgplugin --record 0.1.0 --allow-rebuild
```

The toolchain is pinned by `rust-toolchain.toml`; `cargo` selects it automatically.

`tools/package.py` refuses to overwrite an existing file and verifies that two builds of the
same inputs are identical. `tools/check_release.py` fails when `plugin.json` and `Cargo.toml`
declare different versions, when an archive entry differs from the working tree, or when the
registry's own validators report a problem.

Release order: commit and push `main`, create the release with the package as its asset
(`gh release create vX.Y.Z quick-field-keys-X.Y.Z.rgplugin`), then add
`registry/quick-field-keys.json` in a branch of a `rustgis-plugins` fork and open a pull
request. The entry is:

```json
{
  "id": "quick-field-keys",
  "source": {
    "url": "https://github.com/HaYanJongSeong/rustgis-quick-field-keys/releases/download/vX.Y.Z/quick-field-keys-X.Y.Z.rgplugin",
    "sha256": "<sha256 of that asset>"
  },
  "categories": ["Editing", "Vector"]
}
```

Re-download the published asset and confirm its SHA-256 before opening the pull request. A
submitted pull request is neither an approved nor a merged one.

## Not in git

- `test-artifacts/` — profiles, GUI state and large fixtures. The suites regenerate what
  they need; the small property template they cannot derive is committed under
  `tests/fixtures/`.
- `*.rgplugin` — built by the steps above and published as a release asset. Releases are
  immutable: publish a new version rather than replacing one.

## Layout

| Path | Purpose |
|---|---|
| `plugin.json` | Manifest: commands, panel, ribbon tab, permissions, `minRustgisVersion` |
| `src/runtime.rs` | Command dispatch, capture/navigation, attribute writes |
| `src/publish.rs` | Explicit Save to the original source, with context checks |
| `src/edit_history.rs` | Feature Undo groups and refusals |
| `src/ui.rs` | Panel answers and control state |
| `src/model.rs` | Types, identity and capture-size validation |
| `src/columns.rs`, `src/column_preferences.rs` | Displayed-column chooser and saved names |
| `src/expression_builder.rs` | Reference only: not registered, not compiled into the release module |
| `src/sql_builder*.rs` | Test-only SQL construction; the release uses host-side SQL |
| `tests/` | Python host suites described above |

## Conventions

- No `unwrap`/`expect` in plugin code; both are denied by the lints in `Cargo.toml`.
- Errors are user-facing strings: say what failed and what the user can do next.
- A released package never changes bytes for the same version.
