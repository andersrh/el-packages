#!/usr/bin/env python3
"""Validate that mock produced the exact package NVR CI planned to upload.

Usage: check-mock-results.py <package> <expected-version-release> <result-dir>

Mock rebuilds evaluate %{?dist} inside the chroot. If the correct dist macro
was not propagated, the binary NVR can differ from the SRPM/planned NVR. It is
better to fail here than upload a version the registry checker will never
recognize as the planned package.
"""
import subprocess
import sys
from pathlib import Path


def binary_rpms(result_dir):
    return sorted(
        path for path in Path(result_dir).glob("*.rpm")
        if not path.name.endswith(".src.rpm")
    )


def rpm_name_nvr(path):
    output = subprocess.check_output(
        ["rpm", "-qp", "--qf", "%{NAME}\n%{VERSION}-%{RELEASE}\n", str(path)],
        text=True,
    )
    lines = output.splitlines()
    if len(lines) < 2:
        raise ValueError(f"could not read name and NVR from {path}")
    return lines[0], lines[1]


def validate(package, expected_nvr, result_dir):
    rpms = binary_rpms(result_dir)
    if not rpms:
        return f"mock produced no binary RPMs in {result_dir}"

    saw_package = False
    mismatches = []
    for path in rpms:
        try:
            name, nvr = rpm_name_nvr(path)
        except (subprocess.CalledProcessError, ValueError) as exc:
            return f"could not inspect {path}: {exc}"
        if name != package:
            continue
        saw_package = True
        if nvr == expected_nvr:
            print(f"validated {path.name}: {name} {nvr}")
            return ""
        mismatches.append(f"{path.name} is {name} {nvr}")

    if saw_package:
        details = "; ".join(mismatches) or "no details"
        return f"expected {package} {expected_nvr}, but built {details}"
    return f"mock produced no binary RPM named {package} in {result_dir}"


def main(argv):
    if len(argv) != 4:
        sys.exit(__doc__)
    package, expected_nvr, result_dir = argv[1:]
    error = validate(package, expected_nvr, result_dir)
    if error:
        sys.exit(f"ERROR: {error}")


if __name__ == "__main__":
    main(sys.argv)
