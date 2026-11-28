"""Build the .rgplugin package reproducibly. Run from the repository root.

    python -B tools/package.py [output-path]

The archive holds the same five entries in the same order with a fixed timestamp and
permissions, so the same inputs give the same bytes on any machine where the source files
are byte-identical. Nothing is written if the output path already exists.
"""
from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from pathlib import Path

ENTRIES = ("plugin.json", "plugin.wasm", "README.md", "LICENSE", "LICENSE.FeatureNavEd")
STAMP = (2026, 1, 1, 0, 0, 0)


def archive_bytes(root: Path) -> bytes:
    missing = [name for name in ENTRIES if not (root / name).is_file()]
    if missing:
        raise SystemExit(f"missing required file(s): {', '.join(missing)}")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in ENTRIES:
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, (root / name).read_bytes(), compresslevel=9)
    data = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() is not None:
            raise SystemExit("built archive failed its CRC check")
        if archive.namelist() != list(ENTRIES):
            raise SystemExit(f"unexpected entries: {archive.namelist()}")
        for name in ENTRIES:
            if archive.read(name) != (root / name).read_bytes():
                raise SystemExit(f"archive entry differs from source: {name}")
    return data


def build(root: Path) -> bytes:
    data = archive_bytes(root)
    if archive_bytes(root) != data:
        raise SystemExit("archive is not reproducible")
    return data


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    if len(argv) > 1:
        target = Path(argv[1])
    else:
        version = __import__("json").loads((root / "plugin.json").read_text(encoding="utf-8"))["version"]
        target = root / f"quick-field-keys-{version}.rgplugin"
    if target.exists():
        print(f"refusing to overwrite {target}", file=sys.stderr)
        return 1
    data = build(root)
    target.write_bytes(data)
    print(f"wrote {target}")
    print(f"bytes  {len(data)}")
    print(f"sha256 {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
