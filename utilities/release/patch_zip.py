#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Safely replace file(s) inside a zip without corrupting empty entries.

Do NOT use .NET ZipArchive Update + Expand-Archive for CGRU Windows
release zips: empty ``__init__.py`` files can become ``03 00`` and
Keeper / Python fail to start. Prefer this script or ``7za``.

Examples:
  python patch_zip.py cgru.3.4.1-2.windows-x64.zip ^
    --replace cgru.3.4.1-2.windows-x64/afanasy/python/af.py=../../afanasy/python/af.py ^
    --in-place

  python patch_zip.py in.zip --replace path/in/zip.py=local.py -o out.zip
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import zipfile


def parse_replace(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError(
            "expected ARCNAME=LOCALPATH, got %r" % value
        )
    arcname, local = value.split("=", 1)
    arcname = arcname.replace("\\", "/").lstrip("/")
    if not arcname:
        raise argparse.ArgumentTypeError("empty ARCNAME in %r" % value)
    if not local or not os.path.isfile(local):
        raise argparse.ArgumentTypeError("local file not found: %s" % local)
    return arcname, os.path.abspath(local)


def copy_zip_with_replacements(
    src_zip: str,
    dst_zip: str,
    replacements: dict[str, str],
) -> tuple[int, int]:
    """Rewrite zip, replacing given members. Returns (copied, replaced)."""
    replaced_names = set(replacements)
    copied = 0
    replaced = 0

    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        dst_zip, "w"
    ) as zout:
        existing = set(zin.namelist())
        missing = sorted(replaced_names - existing)
        if missing:
            raise SystemExit(
                "ARCNAME not in zip (first missing): %s" % missing[0]
            )

        for info in zin.infolist():
            name = info.filename
            if name in replacements:
                with open(replacements[name], "rb") as f:
                    data = f.read()
                new_info = zipfile.ZipInfo(filename=name, date_time=info.date_time)
                new_info.compress_type = zipfile.ZIP_DEFLATED
                new_info.external_attr = info.external_attr
                new_info.create_system = info.create_system
                zout.writestr(new_info, data)
                replaced += 1
                continue

            # Re-store exact bytes (keeps empty files as empty).
            zout.writestr(info, zin.read(name))
            copied += 1

    return copied, replaced


def check_empty_members(zip_path: str) -> list[str]:
    """Return member names that should be empty but are not."""
    bad = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            data = zf.read(info.filename)
            if info.file_size == 0 and data:
                bad.append(
                    "%s (file_size=0 but %d bytes: %s)"
                    % (info.filename, len(data), data[:8].hex())
                )
            if data == b"\x03\x00":
                bad.append("%s (corrupt empty marker 03 00)" % info.filename)
    return bad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Replace file(s) in a zip using Python zipfile "
        "(safe for empty __init__.py in CGRU Windows releases)."
    )
    parser.add_argument("zip", help="Input zip path")
    parser.add_argument(
        "--replace",
        action="append",
        required=True,
        type=parse_replace,
        metavar="ARCNAME=LOCALPATH",
        help="Archive member to replace (repeatable)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output zip (default: <input>.patched.zip unless --in-place)",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Replace the input zip atomically",
    )
    parser.add_argument(
        "--no-check",
        action="store_true",
        help="Skip post-write empty-member sanity check",
    )
    args = parser.parse_args(argv)

    src = os.path.abspath(args.zip)
    if not os.path.isfile(src):
        print("Zip not found: %s" % src, file=sys.stderr)
        return 1

    replacements = dict(args.replace)
    if args.in_place and args.output:
        print("Use either --in-place or --output, not both", file=sys.stderr)
        return 1

    if args.in_place:
        dst_final = src
    elif args.output:
        dst_final = os.path.abspath(args.output)
    else:
        root, ext = os.path.splitext(src)
        dst_final = root + ".patched" + (ext or ".zip")

    dst_dir = os.path.dirname(dst_final) or "."
    fd, dst_tmp = tempfile.mkstemp(
        prefix=os.path.basename(dst_final) + ".",
        suffix=".tmp.zip",
        dir=dst_dir,
    )
    os.close(fd)
    os.remove(dst_tmp)

    try:
        copied, replaced = copy_zip_with_replacements(
            src, dst_tmp, replacements
        )
        if not args.no_check:
            bad = check_empty_members(dst_tmp)
            if bad:
                raise SystemExit(
                    "Refusing to write: empty-member check failed:\n  "
                    + "\n  ".join(bad)
                )

        os.replace(dst_tmp, dst_final)
    except Exception:
        if os.path.exists(dst_tmp):
            os.remove(dst_tmp)
        raise

    print("Wrote %s" % dst_final)
    print("Replaced %d, copied %d" % (replaced, copied))
    for arcname, local in sorted(replacements.items()):
        print("  %s <- %s" % (arcname, local))
    return 0


if __name__ == "__main__":
    sys.exit(main())
