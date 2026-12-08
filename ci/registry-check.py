#!/usr/bin/env python3
"""Decide whether an upstream RPM NVR needs to be built.

Queries the Forgejo RPM package registry for already-published versions of
one exact package name. Prints key=value lines suitable for $GITHUB_OUTPUT:

  build=true|false
  buildid=        # "" or ".N" for a forced rebuild of the same upstream NVR
  latest=         # newest version-release currently in the registry
  reason=...

Usage: registry-check.py <package> <upstream-nvr> <force> <base-url> <owner> [dist]

Example: registry-check.py scx-scheds 1.1.5-1.el10 false \
    https://forge.example.com anders .el10
"""
import functools
import json
import os
import re
import sys
import urllib.parse
import urllib.request

try:
    import rpm
except ImportError:  # pragma: no cover - this tool is meant to run on EL
    sys.exit("the python3 rpm module is required (install rpm-build/python3-rpm)")


def read_json(url, token=None):
    headers = {
        "Accept": "application/json",
        "User-Agent": "el-packages-ci",
    }
    if token:
        headers["Authorization"] = f"token {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def iter_registry_entries(base_url, owner, package_name, token=None):
    """Yield registry entries for a search, following ?page=N until empty."""
    page = 1
    while True:
        query = urllib.parse.urlencode({
            "type": "rpm",
            "q": package_name,
            "limit": "50",
            "page": str(page),
        })
        url = f"{base_url}/api/v1/packages/{urllib.parse.quote(owner, safe='')}?{query}"
        items = read_json(url, token)
        if not items:
            return
        yield from items
        page += 1


def split_nvr(nvr):
    if "-" not in nvr:
        raise ValueError(f"not an RPM version-release string: {nvr!r}")
    version, release = nvr.split("-", 1)
    if not version or not release:
        raise ValueError(f"not an RPM version-release string: {nvr!r}")
    return version, release


def compare_nvrs(left, right):
    lv, lr = split_nvr(left)
    rv, rr = split_nvr(right)
    return rpm.labelCompare(("0", lv, lr), ("0", rv, rr))


def rebuild_counters(entries, package_name, upstream_nvr, dist):
    """Return downstream rebuild counters matching upstream_nvr.

    The normal upstream NVR is considered counter 0. Forced rebuilds insert
    .N before dist, so 1.1.5-1.2.el10 is counter 2 for upstream
    1.1.5-1.el10.
    """
    if not upstream_nvr.endswith(dist):
        return []
    stem = upstream_nvr[:-len(dist)]
    pat = re.compile(r"^" + re.escape(stem) + r"(?:\.(\d+))?" + re.escape(dist) + r"$")
    return [
        int(match.group(1) or 0)
        for entry in entries
        if entry.get("name") == package_name
        for match in [pat.match(entry.get("version", ""))]
        if match
    ]


def decide(package_name, upstream_nvr, force, entries, dist):
    matching = [e for e in entries if e.get("name") == package_name]
    latest = None
    if matching:
        latest = max(
            (e.get("version", "") for e in matching),
            key=functools.cmp_to_key(compare_nvrs),
        )

    counters = rebuild_counters(matching, package_name, upstream_nvr, dist)
    if counters:
        if force == "true":
            return True, f".{max(counters) + 1}", latest, "forced-rebuild"
        return False, "", latest, "already-published"

    if latest is None:
        return True, "", "", "not-published"

    if not latest.endswith(dist):
        return True, "", latest, "dist-changed"

    comparison = compare_nvrs(upstream_nvr, latest)
    if comparison > 0:
        return True, "", latest, "upstream-newer"
    if comparison == 0:
        # Normally the exact match is caught by rebuild_counters(). This is a
        # defensive fallback for unusual dist strings.
        return False, "", latest, "already-published"
    return False, "", latest, "registry-newer"


def main(argv):
    if len(argv) not in (6, 7):
        sys.exit(__doc__)
    package_name, upstream_nvr, force, base_url, owner = argv[1:6]
    dist = argv[6] if len(argv) == 7 else ".el10"
    split_nvr(upstream_nvr)

    token = os.environ.get("FORGEJO_TOKEN")
    entries = list(iter_registry_entries(base_url, owner, package_name, token))
    build, buildid, latest, reason = decide(package_name, upstream_nvr, force, entries, dist)

    print(f"build={'true' if build else 'false'}")
    print(f"buildid={buildid}")
    print(f"latest={latest or ''}")
    print(f"reason={reason}")


if __name__ == "__main__":
    main(sys.argv)
