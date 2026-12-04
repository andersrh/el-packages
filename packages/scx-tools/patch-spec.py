#!/usr/bin/env python3
"""Remove scxtui from the scx-tools binary payload.

scxtui has moved back to the sched-ext/scx repository and is already shipped
by scx-scheds. Shipping the copy built from scx-loader as well makes the two
packages uninstallable together because both own /usr/bin/scxtui. The upstream
specs otherwise require each other, so this downstream patch is required for a
working repository.
"""
import sys


OLD = "    -maxdepth 1 -type f -executable ! -name '*.so' ! -name 'xtask' \\\n"
NEW = "    -maxdepth 1 -type f -executable ! -name '*.so' ! -name 'xtask' ! -name 'scxtui' \\\n"


def main(argv):
    if len(argv) != 2:
        sys.exit(f"usage: {argv[0]} <spec>")
    path = argv[1]
    with open(path, encoding="utf-8") as f:
        text = f.read()

    if NEW in text:
        print("scxtui is already excluded")
        return
    if OLD not in text:
        sys.exit("could not find the scx-tools install anchor; upstream spec may have changed")

    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(OLD, NEW, 1))
    print("excluded scxtui from scx-tools")


if __name__ == "__main__":
    main(sys.argv)
