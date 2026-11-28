"""Check a release before publishing. Run from the repository root.

    python -B tools/check_release.py [package.rgplugin] [--registry-scripts PATH]

Checks, in order:
  * plugin.json and Cargo.toml declare the same version (a version bump must change both);
  * the entry declared by the manifest exists and its SHA-256 is printed;
  * the package, when given, contains exactly the five release entries and each entry is
    byte-identical to the working tree file;
  * the manifest, tab and panel pass the registry's own validators, and the module loads,
    when a clone of opengeos/rustgis-plugins is named with --registry-scripts.

Exit status is 0 only when every check passes.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ENTRIES = ["plugin.json", "plugin.wasm", "README.md", "LICENSE", "LICENSE.FeatureNavEd"]


def cargo_version(root: Path) -> str | None:
    text = (root / "Cargo.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, flags=re.MULTILINE)
    return match.group(1) if match else None


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    problems: list[str] = []
    package: Path | None = None
    registry: Path | None = None
    args = argv[1:]
    while args:
        arg = args.pop(0)
        if arg == "--registry-scripts":
            if not args:
                print("--registry-scripts needs a path", file=sys.stderr)
                return 2
            registry = Path(args.pop(0))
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
        digest = hashlib.sha256(module.read_bytes()).hexdigest()
        print(f"module bytes  {module.stat().st_size}")
        print(f"module sha256 {digest}")

    if package is not None:
        if not package.is_file():
            problems.append(f"package not found: {package}")
        else:
            data = package.read_bytes()
            print(f"package bytes  {len(data)}")
            print(f"package sha256 {hashlib.sha256(data).hexdigest()}")
            try:
                with zipfile.ZipFile(package) as archive:
                    if archive.testzip() is not None:
                        problems.append("package failed its CRC check")
                    names = archive.namelist()
                    if names != ENTRIES:
                        problems.append(f"package entries are {names}, expected {ENTRIES}")
                    for name in ENTRIES:
                        source = root / name
                        if name in names and source.is_file() and archive.read(name) != source.read_bytes():
                            problems.append(f"package entry is not the working tree file: {name}")
            except zipfile.BadZipFile:
                problems.append("package is not a readable zip archive")

    if registry is not None:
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
