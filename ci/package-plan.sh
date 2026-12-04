#!/bin/bash
# Download upstream spec files and decide which packages need building.
#
# Usage: package-plan.sh <server> <owner> <force> <dist> <plan-file> <spec-dir> <package-dir>...
#
# Each package directory must contain upstream.env with UPSTREAM_SPEC_URL.
# The output plan is pipe-separated:
#   package|downloaded-spec-path|upstream-nvr|buildid|package-dir
set -euo pipefail

if [ "$#" -lt 7 ]; then
  echo "usage: $0 <server> <owner> <force> <dist> <plan-file> <spec-dir> <package-dir>..." >&2
  exit 2
fi

server="$1"
owner="$2"
force="$3"
dist="$4"
plan_file="$(realpath -m "$5")"
spec_dir="$(realpath -m "$6")"
shift 6

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$(dirname "$plan_file")" "$spec_dir"
: > "$plan_file"

count=0
for package_dir in "$@"; do
  [ -d "$package_dir" ] || continue
  package="$(basename "$package_dir")"
  env_file="$package_dir/upstream.env"
  if [ ! -f "$env_file" ]; then
    echo "ERROR: $package_dir does not contain upstream.env" >&2
    exit 1
  fi

  UPSTREAM_SPEC_URL=""
  # shellcheck disable=SC1090
  . "$env_file"
  if [ -z "$UPSTREAM_SPEC_URL" ]; then
    echo "ERROR: UPSTREAM_SPEC_URL is empty in $env_file" >&2
    exit 1
  fi

  spec="$spec_dir/$package.spec"
  echo "==> $package: downloading upstream spec"
  curl -fsSL --retry 3 --retry-delay 5 -o "$spec" "$UPSTREAM_SPEC_URL"

  nvr="$(rpmspec -q --srpm --qf '%{version}-%{release}\n' --define "dist $dist" "$spec" | sed -n '1p')"
  if [ -z "$nvr" ]; then
    echo "ERROR: could not query NVR from $spec" >&2
    exit 1
  fi
  echo "==> $package: upstream NVR is $nvr"

  check="$(python3 "$script_dir/registry-check.py" "$package" "$nvr" "$force" "$server" "$owner" "$dist")"
  echo "$check" | sed 's/^/    /'
  build="$(printf '%s\n' "$check" | sed -n 's/^build=//p')"
  buildid="$(printf '%s\n' "$check" | sed -n 's/^buildid=//p')"

  if [ "$build" = "true" ]; then
    printf '%s|%s|%s|%s|%s\n' "$package" "$spec" "$nvr" "$buildid" "$(realpath -m "$package_dir")" >> "$plan_file"
    count=$((count + 1))
  fi
done

echo "planned $count package build(s)"
