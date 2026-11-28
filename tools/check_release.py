"""Check a release before publishing, or verify an already published asset.

    python -B tools/check_release.py                          # tree only
    python -B tools/check_release.py PKG.rgplugin             # tree + new package
    python -B tools/check_release.py PKG.rgplugin --registry-scripts ../rustgis-plugins/scripts
    python -B tools/check_release.py --asset PKG.rgplugin     # verify a published asset

`--asset` checks the file against `release/<version>.json` when that record exists: its overall
SHA-256, its entry list and every entry's bytes. Without a record it compares normalized content
against the working tree, so a checkout with different line endings does not produce a false
failure.

When a package is checked against the working tree, differences that are only CRLF versus LF are
reported as `note:` and do not fail, because line endings depend on the checkout while the
published asset is fixed.

Exit status is 0 only when every check passes.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ENTRIES = ["plugin.json", "plugin.wasm", "README.md", "LICENSE", "LICENSE.FeatureNavEd"]
BINARY = (".wasm", ".png", ".zip", ".rgplugin")


def cargo_version(root: Path) -> str | None:
    text = (root / "Cargo.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, flags=re.MULTILINE)
    return match.group(1) if match else None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def read_package(path: Path) -> tuple[list[str], dict[str, bytes]]:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("archive failed its CRC check")
        names = archive.namelist()
        return names, {name: archive.read(name) for name in names}


def check_asset_against_record(root: Path, package: Path, manifest: dict, problems: list[str]) -> None:
    data = package.read_bytes()
    recorded_asset = manifest["asset"]
    print(f"record sha256  {recorded_asset['sha256']}")
    print(f"asset  sha256  {sha256(data)}")
    if len(data) != recorded_asset["bytes"]:
        problems.append(f"asset is {len(data)} bytes, record says {recorded_asset['bytes']}")
    if sha256(data) != recorded_asset["sha256"]:
        problems.append("asset SHA-256 differs from the release record")
    try:
        names, entries = read_package(package)
    except (ValueError, zipfile.BadZipFile) as error:
        problems.append(f"cannot read the asset: {error}")
        return
    recorded = manifest["entries"]
    if names != [entry["name"] for entry in recorded]:
        problems.append(f"entry list {names} differs from the record")
    for entry in recorded:
        name = entry["name"]
        if name not in entries:
            problems.append(f"entry missing from asset: {name}")
            continue
        digest = sha256(entries[name])
        if len(entries[name]) != entry["bytes"] or digest != entry["sha256"]:
            problems.append(f"entry differs from the record: {name}")
        elif entry["line_endings"] != "binary" and sha256(normalized(entries[name])) != entry["sha256_lf"]:
            problems.append(f"entry normalized content differs from the record: {name}")
    print(f"entries checked {len(recorded)}")


def check_package_against_tree(root: Path, package: Path, problems: list[str]) -> None:
    data = package.read_bytes()
    print(f"package bytes  {len(data)}")
    print(f"package sha256 {sha256(data)}")
    try:
        names, entries = read_package(package)
    except (ValueError, zipfile.BadZipFile) as error:
        problems.append(f"cannot read the package: {error}")
        return
    if names != ENTRIES:
        problems.append(f"package entries are {names}, expected {ENTRIES}")
    for name in ENTRIES:
        source = root / name
        if name not in entries or not source.is_file():
            continue
        source_bytes = source.read_bytes()
        if entries[name] == source_bytes:
            continue
        if name.lower().endswith(BINARY):
            problems.append(f"package entry differs from the working tree file: {name}")
        elif normalized(entries[name]) == normalized(source_bytes):
            print(f"note: {name} differs only in line endings")
        else:
            problems.append(f"package entry content differs from the working tree file: {name}")


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    problems: list[str] = []
    package: Path | None = None
    registry: Path | None = None
    asset_mode = False
    args = argv[1:]
    while args:
        arg = args.pop(0)
        if arg == "--registry-scripts":
            if not args:
                print("--registry-scripts needs a path", file=sys.stderr)
                return 2
            registry = Path(args.pop(0))
        elif arg == "--asset":
            asset_mode = True
        elif package is None:
            package = Path(arg)
        else:
            print(f"unexpected argument: {arg}", file=sys.stderr)
            return 2

    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    print(f"version       {manifest['version']}")
    print(f"id            {manifest['id']}")
    print(f"min RustGIS   {manifest.get('minRustgisVersion')}")

    if cargo_version(root) != manifest["version"]:
        problems.append(
            f"Cargo.toml version {cargo_version(root)!r} differs from plugin.json {manifest['version']!r}"
        )

    entry = manifest.get("entry", "plugin.wasm")
    module = root / entry
    if not module.is_file():
        problems.append(f"declared entry is missing: {entry}")
    else:
        print(f"module bytes  {module.stat().st_size}")
        print(f"module sha256 {sha256(module.read_bytes())}")

    record = root / "release" / f"{manifest['version']}.json"
    if package is not None:
        if not package.is_file():
            problems.append(f"package not found: {package}")
        elif asset_mode and record.is_file():
            check_asset_against_record(root, package, json.loads(record.read_text(encoding="utf-8")), problems)
        else:
            if asset_mode:
                print(f"note: no release record at {record.relative_to(root)}; comparing to the working tree")
            check_package_against_tree(root, package, problems)
    elif record.is_file():
        recorded = json.loads(record.read_text(encoding="utf-8"))
        print(f"release record {record.relative_to(root)} -> {recorded['asset']['sha256']}")

    if registry is not None and module.is_file():
        sys.path.insert(0, str(registry))
        try:
            import build  # type: ignore[import-not-found]
        except ImportError as error:
            problems.append(f"cannot import the registry build checks: {error}")
        else:
            build.problems.clear()
            for check in (build.check_manifest, build.check_tab, build.check_panel):
                check(manifest, "plugin.json")
            build.check_module(module.read_bytes(), entry)
            problems.extend(build.problems)
            print(f"registry checks {len(build.problems)} problem(s)")

    for problem in problems:
        print(f"PROBLEM: {problem}")
    print("RESULT", "FAIL" if problems else "OK")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
