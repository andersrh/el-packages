#!/usr/bin/env python3
"""Insert a downstream rebuild counter before %{?dist} in a spec file.

Usage: add-buildid.py <spec> <buildid>

buildid must start with a dot, for example ".1". This turns
"Release: 1%{?dist}" into "Release: 1.1%{?dist}". If the release does not
use a dist macro, the buildid is appended to the release instead.
"""
import re
import sys


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    path, buildid = argv[1:]
    if not re.fullmatch(r"\.\d+", buildid):
        sys.exit(f"buildid must be a dot followed by digits, got {buildid!r}")

    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    release_re = re.compile(r"^(Release\s*:\s*)(\S+)(.*?)$")
    changed = False
    for i, line in enumerate(lines):
        match = release_re.match(line.rstrip("\n"))
        if not match:
            continue
        prefix, release, suffix = match.groups()
        if "%{?dist}" in release:
            release = release.replace("%{?dist}", buildid + "%{?dist}", 1)
        elif "%{dist}" in release:
            release = release.replace("%{dist}", buildid + "%{dist}", 1)
        else:
            release += buildid
        lines[i] = prefix + release + suffix + "\n"
        changed = True
        break

    if not changed:
        sys.exit(f"no Release tag found in {path}")

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)


if __name__ == "__main__":
    main(sys.argv)
