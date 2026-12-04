# el-packages

RPM packages for Enterprise Linux 10 (AlmaLinux, Rocky, RHEL and compatible),
built and published with Forgejo Actions.

The packages are published in the Forgejo RPM registry group `el-packages` and
are GPG-signed. Only `x86_64` is currently built.

## Available packages

| Package | Description | Upstream source |
| --- | --- | --- |
| `scx-scheds` | sched_ext schedulers and user-space tools, including `scxtui` | [sched-ext/scx](https://github.com/sched-ext/scx), using the [CachyOS Fedora spec](https://github.com/CachyOS/copr-linux-cachyos/tree/master/sources/scx-scheds) |
| `scx-tools` | `scx_loader` D-Bus service and `scxctl` command-line client | [sched-ext/scx-loader](https://github.com/sched-ext/scx-loader), using the [CachyOS Fedora spec](https://github.com/CachyOS/copr-linux-cachyos/tree/master/sources/scx-tools) |
| `scx-manager` | Simple Qt GUI for managing schedulers through `scx_loader` | [cachyos/scx-manager](https://github.com/cachyos/scx-manager), using the [CachyOS Fedora spec](https://github.com/CachyOS/copr-linux-cachyos/tree/master/sources/scx-manager) |

`scx-tools` is built because upstream's `scx-scheds` package has a hard
runtime dependency on it. Its spec is patched during the build so that it does
not ship `/usr/bin/scxtui`; that binary has moved to `scx-scheds` upstream and
shipping it in both packages would make them conflict with each other.

EL10's stock kernel is built with `CONFIG_SCHED_CLASS_EXT=y`, so the schedulers
can be used without installing a replacement kernel.

## Enable the repository

1. Import the package-signing key:

   ```sh
   sudo rpm --import https://pc-rytteren.dk/forge/anders/el-packages/raw/branch/master/RPM-GPG-KEY-el-packages
   ```

2. Add the repository:

   ```sh
   sudo dnf config-manager --add-repo="https://pc-rytteren.dk/forge/api/packages/anders/rpm/el-packages.repo"
   ```

3. Install the sched_ext packages:

   ```sh
   sudo dnf install scx-scheds scx-tools
   ```

   The Qt GUI is optional:

   ```sh
   sudo dnf install scx-manager
   ```

## Using sched_ext

A scheduler can be run directly, for example:

```sh
sudo scx_rusty
```

It can also be managed through `scx_loader` and `scxctl`:

```sh
scxctl list
sudo scxctl start --sched rusty
scxctl get
sudo scxctl stop
```

`scx_loader` is D-Bus activated when needed. To start a configured default
scheduler at boot, create `/etc/scx_loader/config.toml` (the example is
`/usr/share/scx_loader/config.toml`) and enable the service:

```sh
sudo systemctl enable --now scx_loader.service
```

## Automatic builds

`.forgejo/workflows/build.yml` runs daily at 04:30, on relevant pushes, and
manually. For each directory under `packages/` it:

1. downloads the upstream spec configured in `upstream.env`,
2. compares the upstream NVR with the newest NVR in the Forgejo RPM registry,
3. builds only packages whose upstream NVR is newer, using mock's
   `alma+epel-10-x86_64` chroot,
4. signs the resulting RPMs,
5. uploads them to the `el-packages` RPM registry group, and
6. links the managed packages to this git repository's Packages tab.

A manual workflow run forces rebuilds. Rebuilds of an unchanged upstream NVR
get a numeric suffix before `.el10` (for example `1.1.5-1.1.el10`) so they do
not collide with the already-published build.

The build plan checks the public Forgejo package API without credentials.
The package write token is only set for uploads and package linking. The
build and publishing steps still share a runner, so this does not isolate
publishing from code that can modify the runner environment during a build.

The workflow needs these repository secrets:

- `PACKAGE_TOKEN` - Forgejo token with package write permission
- `GPG_PRIVATE_KEY` - ASCII-armored RPM signing key
- `GPG_PASSPHRASE` - passphrase for the signing key, if it has one

## Adding another package

Create `packages/<name>/upstream.env` with:

```sh
UPSTREAM_SPEC_URL=https://example.org/path/to/package.spec
```

If the upstream spec needs a small EL-specific correction, add an executable
`packages/<name>/patch-spec.py` which accepts the copied spec path as its only
argument. Such patches should be anchored and fail loudly when upstream changes
the relevant part of the spec, rather than silently producing a wrong package.
