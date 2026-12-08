# Agent notes

This repository targets Enterprise Linux 10 x86_64. CI scripts use bash and
Python's standard library plus the EL `rpm` Python module.

Useful verification commands:

```sh
python3 -m unittest discover -s tests -v
python3 -m py_compile ci/*.py tests/*.py
bash -n ci/*.sh
```

The workflow shell snippets can also be syntax-checked by extracting each
`run:` block from `.forgejo/workflows/build.yml` and piping it to `bash -n`.

Package-specific downstream changes belong in `packages/<name>/patch-spec.py`
and should fail loudly if their upstream spec anchor changes. Do not vendor or
manually edit upstream spec files in `packages/`; CI downloads them fresh from
the direct URL or EPEL dist-git configuration in `upstream.env`.

Patch scripts run during package planning, before registry comparison, because they can
change the candidate NVR.
