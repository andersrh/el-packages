#!/bin/bash
# Download upstream spec files and decide which packages need building.
#
# Usage: package-plan.sh <server> <owner> <force> <dist> <plan-file> <spec-dir> <package-dir>...
#
# Each package directory must contain upstream.env with either UPSTREAM_SPEC_URL
# or EPEL_PACKAGE/EPEL_MAJOR. EPEL_PACKAGE uses the newest numeric epel<major>.N
# branch and its corresponding minor-version dist tag. Package patch scripts are
# applied before registry comparison so downstream NVR changes are compared
# correctly.
#
# The output plan is pipe-separated:
#   package|downloaded-spec-path|candidate-nvr|buildid|package-dir|dist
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
  EPEL_PACKAGE=""
  EPEL_MAJOR=""
  # shellcheck disable=SC1090
  . "$env_file"

  package_dist="$dist"
  if [ -n "$EPEL_PACKAGE" ]; then
    if [ -z "$EPEL_MAJOR" ]; then
      echo "ERROR: EPEL_MAJOR is empty in $env_file" >&2
      exit 1
    fi
    epel_info="$(python3 "$script_dir/latest-epel-branch.py" "$EPEL_PACKAGE" "$EPEL_MAJOR")"
    branch="$(printf '%s\n' "$epel_info" | sed -n 's/^branch=//p')"
    package_dist="$(printf '%s\n' "$epel_info" | sed -n 's/^dist=//p')"
    UPSTREAM_SPEC_URL="$(printf '%s\n' "$epel_info" | sed -n 's/^spec_url=//p')"
    echo "==> $package: using $branch (dist $package_dist)"
  fi

  if [ -z "$UPSTREAM_SPEC_URL" ]; then
    echo "ERROR: no upstream spec URL configured in $env_file" >&2
    exit 1
  fi

  spec="$spec_dir/$package.spec"
  echo "==> $package: downloading upstream spec"
  curl -fsSL --retry 3 --retry-delay 5 -o "$spec" "$UPSTREAM_SPEC_URL"

  upstream_nvr="$(rpmspec -q --srpm --qf '%{version}-%{release}\n' --define "dist $package_dist" "$spec" | sed -n '1p')"
  if [ -z "$upstream_nvr" ]; then
    echo "ERROR: could not query upstream NVR from $spec" >&2
    exit 1
  fi
  echo "==> $package: upstream NVR is $upstream_nvr"

  patch_script="$package_dir/patch-spec.py"
  if [ -x "$patch_script" ]; then
    echo "==> $package: applying $patch_script"
    "$patch_script" "$spec"
  fi

  nvr="$(rpmspec -q --srpm --qf '%{version}-%{release}\n' --define "dist $package_dist" "$spec" | sed -n '1p')"
  if [ -z "$nvr" ]; then
    echo "ERROR: could not query candidate NVR from $spec" >&2
    exit 1
  fi
  if [ "$nvr" != "$upstream_nvr" ]; then
    echo "==> $package: downstream candidate NVR is $nvr"
  fi

  check="$(python3 "$script_dir/registry-check.py" "$package" "$nvr" "$force" "$server" "$owner" "$package_dist")"
  echo "$check" | sed 's/^/    /'
  build="$(printf '%s\n' "$check" | sed -n 's/^build=//p')"
  buildid="$(printf '%s\n' "$check" | sed -n 's/^buildid=//p')"

  if [ "$build" = "true" ]; then
    printf '%s|%s|%s|%s|%s|%s\n' "$package" "$spec" "$nvr" "$buildid" "$(realpath -m "$package_dir")" "$package_dist" >> "$plan_file"
    count=$((count + 1))
  fi
done

echo "planned $count package build(s)"
