#!/usr/bin/env python3
"""Resolve the newest numeric EPEL minor branch for a Fedora dist-git package.

Uses Fedora Pagure's public API. For EPEL 10 this prefers epel10.3 over
epel10.2 and epel10, and will automatically prefer epel10.4 once that branch
exists. Prints key=value lines for shell consumption.

Usage: latest-epel-branch.py <dist-git-package> <epel-major>
"""
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://src.fedoraproject.org/api/0/rpms/{package}/git/branches"
RAW_SPEC = "https://src.fedoraproject.org/rpms/{package}/raw/{branch}/f/{package}.spec"


def read_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "el-packages-ci",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def latest_minor_branch(branches, epel_major):
    """Return (branch, minor) for the numerically newest epel<major>.N branch."""
    pattern = re.compile(r"^epel" + re.escape(str(epel_major)) + r"\.(\d+)$")
    candidates = []
    for branch in branches:
        match = pattern.match(branch)
        if match:
            candidates.append((int(match.group(1)), branch))
    if not candidates:
        raise ValueError(f"no epel{epel_major}.<minor> branches found")
    minor, branch = max(candidates)
    return branch, minor


def resolve(package, epel_major):
    quoted_package = urllib.parse.quote(package, safe="")
    data = read_json(API.format(package=quoted_package))
    branches = data.get("branches", {})
    if isinstance(branches, dict):
        branch_names = branches.keys()
    else:
        branch_names = branches
    branch, minor = latest_minor_branch(branch_names, epel_major)
    return {
        "branch": branch,
        "minor": str(minor),
        "dist": f".el{epel_major}_{minor}",
        "spec_url": RAW_SPEC.format(
            package=quoted_package,
            branch=urllib.parse.quote(branch, safe=""),
        ),
    }


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    package, epel_major = argv[1:]
    if not re.fullmatch(r"[A-Za-z0-9._+-]+", package):
        sys.exit(f"invalid dist-git package name: {package!r}")
    if not re.fullmatch(r"\d+", epel_major):
        sys.exit(f"invalid EPEL major version: {epel_major!r}")

    try:
        values = resolve(package, epel_major)
    except Exception as exc:
        sys.exit(f"could not resolve newest EPEL {epel_major} branch for {package}: {exc}")

    for key in ("branch", "minor", "dist", "spec_url"):
        print(f"{key}={values[key]}")


if __name__ == "__main__":
    main(sys.argv)
