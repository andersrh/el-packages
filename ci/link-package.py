#!/usr/bin/env python3
"""Link an uploaded Forgejo package to a repository, idempotently.

Usage: link-package.py <server> <owner> <type> <package-name> <repo-name> [--missing-ok]

FORGEJO_TOKEN must be set in the environment. The token needs write access to
packages for the owner. The package must already exist in the registry unless
--missing-ok is given.
"""
import json
import os
import sys
import urllib.parse
import urllib.request


def quote(value):
    return urllib.parse.quote(value, safe="")


def request_json(url, token, method="GET"):
    req = urllib.request.Request(
        url,
        data=b"" if method == "POST" else None,
        headers={
            "Accept": "application/json",
            "Authorization": f"token {token}",
            "User-Agent": "el-packages-ci",
        },
        method=method,
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        if 200 <= resp.status < 300:
            body = resp.read()
            return json.loads(body) if body else None
        raise RuntimeError(f"unexpected HTTP {resp.status} for {url}")


def package_entries(server, owner, package_type, package_name, token):
    entries = []
    page = 1
    while True:
        query = urllib.parse.urlencode({
            "type": package_type,
            "q": package_name,
            "limit": "50",
            "page": str(page),
        })
        url = f"{server}/api/v1/packages/{quote(owner)}?{query}"
        items = request_json(url, token)
        if not items:
            return entries
        entries.extend(items)
        page += 1


def main(argv):
    args = argv[1:]
    missing_ok = "--missing-ok" in args
    args = [arg for arg in args if arg != "--missing-ok"]
    if len(args) != 5:
        sys.exit(__doc__)
    server, owner, package_type, package_name, repo_name = args
    token = os.environ.get("FORGEJO_TOKEN")
    if not token:
        sys.exit("FORGEJO_TOKEN is not set")

    entries = [
        entry for entry in package_entries(server, owner, package_type, package_name, token)
        if entry.get("name") == package_name
    ]
    if not entries:
        message = f"package {package_type}/{package_name} was not found in the registry"
        if missing_ok:
            print(f"skipping {package_name}: {message}")
            return
        sys.exit(message)

    linked = {
        (entry.get("repository") or {}).get("name", "").lower()
        for entry in entries
    }
    if repo_name.lower() in linked:
        print(f"{package_name} is already linked to {repo_name}")
        return

    url = (
        f"{server}/api/v1/packages/{quote(owner)}/{quote(package_type)}"
        f"/{quote(package_name)}/-/link/{quote(repo_name)}"
    )
    request_json(url, token, method="POST")
    print(f"linked {package_name} to {repo_name}")


if __name__ == "__main__":
    main(sys.argv)
