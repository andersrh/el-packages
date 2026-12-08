#!/usr/bin/env python3
"""Patch EPEL's mpv spec for this repository.

The EPEL 10 spec disables X11. This downstream build enables X11 again and
increments the numeric part of Release by one so the patched package is newer
than the corresponding upstream EPEL package.
"""
import re
import sys

X11_DISABLED = "%bcond x11 %[%{undefined rhel} || 0%{?rhel} < 10]"
X11_ENABLED = "%bcond x11 1"


def patch_spec(path):
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    x11_indexes = [i for i, line in enumerate(lines) if line.rstrip("\n") == X11_DISABLED]
    if len(x11_indexes) != 1:
        sys.exit(
            f"expected exactly one EPEL X11-disabling anchor in {path}, "
            f"found {len(x11_indexes)}; review the upstream spec"
        )
    lines[x11_indexes[0]] = X11_ENABLED + "\n"

    release_re = re.compile(r"^(\s*Release\s*:\s*)(\d+)(\S*)(\s*)$")
    release_indexes = []
    for i, line in enumerate(lines):
        if release_re.match(line.rstrip("\n")):
            release_indexes.append(i)
    if len(release_indexes) != 1:
        sys.exit(
            f"expected exactly one numeric Release tag in {path}, "
            f"found {len(release_indexes)}; review the upstream spec"
        )

    i = release_indexes[0]
    match = release_re.match(lines[i].rstrip("\n"))
    prefix, release, suffix, trailing = match.groups()
    lines[i] = f"{prefix}{int(release) + 1}{suffix}{trailing}\n"

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"enabled X11 and bumped Release from {release} to {int(release) + 1}")


def main(argv):
    if len(argv) != 2:
        sys.exit("usage: patch-spec.py <spec>")
    patch_spec(argv[1])


if __name__ == "__main__":
    main(sys.argv)
