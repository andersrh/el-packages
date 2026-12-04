#!/bin/bash
# Build SRPMs for all entries in a package plan.
#
# Usage: build-srpms.sh <plan-file> <workdir> <srpm-plan-out> <dist>
#
# Input plan lines:
#   package|downloaded-spec-path|upstream-nvr|buildid|package-dir
# Output lines:
#   package|srpm-path|final-nvr
set -euo pipefail

if [ "$#" -ne 4 ]; then
  echo "usage: $0 <plan-file> <workdir> <srpm-plan-out> <dist>" >&2
  exit 2
fi

plan_file="$(realpath -m "$1")"
workdir="$(realpath -m "$2")"
srpm_plan="$(realpath -m "$3")"
dist="$4"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$workdir" "$(dirname "$srpm_plan")"
: > "$srpm_plan"

while IFS='|' read -r package upstream_spec upstream_nvr buildid source_package_dir; do
  [ -n "${package:-}" ] || continue
  echo "==> preparing SRPM for $package ($upstream_nvr)"

  package_dir="$workdir/$package"
  mkdir -p "$package_dir/sources" "$package_dir/rpmbuild"
  spec="$package_dir/$package.spec"
  cp "$upstream_spec" "$spec"

  patch_script="$source_package_dir/patch-spec.py"
  if [ -n "$source_package_dir" ] && [ -x "$patch_script" ]; then
    echo "    applying $patch_script"
    "$patch_script" "$spec"
  fi

  if [ -n "$buildid" ]; then
    python3 "$script_dir/add-buildid.py" "$spec" "$buildid"
  fi

  final_nvr="$(rpmspec -q --srpm --qf '%{version}-%{release}\n' --define "dist $dist" "$spec" | sed -n '1p')"
  if [ -z "$final_nvr" ]; then
    echo "ERROR: could not query final NVR from $spec" >&2
    exit 1
  fi
  echo "    final NVR: $final_nvr"

  spectool -g -C "$package_dir/sources" "$spec"
  rpmbuild -bs \
    --define "_topdir $package_dir/rpmbuild" \
    --define "_sourcedir $package_dir/sources" \
    --define "dist $dist" \
    "$spec"

  srpms=("$package_dir"/rpmbuild/SRPMS/*.src.rpm)
  if [ "${#srpms[@]}" -ne 1 ] || [ ! -f "${srpms[0]}" ]; then
    echo "ERROR: expected exactly one SRPM for $package, found ${#srpms[@]}" >&2
    exit 1
  fi

  printf '%s|%s|%s\n' "$package" "${srpms[0]}" "$final_nvr" >> "$srpm_plan"
done < "$plan_file"
