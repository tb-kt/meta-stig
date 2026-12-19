# meta-stig

Yocto layer that hardens an image according to the *Canonical Ubuntu 22.04 LTS
STIG, Version 2 Release 1*. Add the layer, build your usual image, and the image
comes out hardened. No image recipe has to be changed.

The STIG is written for Ubuntu. This layer applies the same settings to the
equivalent OpenEmbedded packages. It does not make a Yocto system an Ubuntu
system, and some rules cannot be met by a build layer at all: read
[What stays open](#what-stays-open) before you claim compliance.

## Requirements

| | |
|---|---|
| Yocto release | scarthgap (5.0 LTS), which is also what OpenSTLinux 6.x uses |
| Required layers | `meta-oe`, `meta-python`, `meta-networking` (from meta-openembedded) |
| Recommended layer | `meta-security`, for AIDE and AppArmor (V-260556, V-260557, V-260582 to V-260586) |
| Init system | systemd |

The OpenSTLinux distributions already meet these requirements, except that
`meta-security` has to be added.

## First steps

1. Add the layers.

   ```bash
   bitbake-layers add-layer ../meta-security ../meta-stig
   ```

2. With Poky, select systemd in `local.conf`. OpenSTLinux does this already.

   ```
   INIT_MANAGER = "systemd"
   ```

3. **Create an administrator account.** The STIG forbids root logins, so root is
   locked. Without another account nobody can log in to the image; the build warns
   about this. In `local.conf`:

   ```
   INHERIT += "extrausers"
   EXTRA_USERS_PARAMS = "useradd -m -G sudo -p '<hash>' admin;"
   ```

   Create `<hash>` with `openssl passwd -6` and put a backslash before every `$`.
   The password has to be changed at the first logon. The new one must satisfy the
   STIG: 15 characters, with upper case, lower case, digit and special character.

4. Build the image as usual.

   ```bash
   bitbake st-image-weston
   ```

5. Check the running system. The output names every rule that is still open.

   ```bash
   sudo stig-verify -q
   ```

## What changes in your image

These follow from the STIG but may surprise you on a development board:

* `debug-tweaks` and the other features that give root access without a password are
  removed from `IMAGE_FEATURES`, and autologin is removed from the serial console.
* Dropbear is replaced by OpenSSH.
* The firewall drops all incoming connections except SSH. Open more ports with
  `STIG_FIREWALL_ALLOW`.
* WLAN and USB storage drivers are blocked.
* An account is locked after three failed logons, until an administrator runs
  `faillock --user <name> --reset`.
* **The device powers off when the audit log cannot be written because the disk is
  full** (V-260594). See `STIG_AUDIT_DISK_FULL_ACTION`.
* `/var/log` is on persistent storage.
* Accounts with an empty password, such as `weston` in OpenSTLinux, are locked. The
  graphical session still starts.

## Settings

Set these in `local.conf` or in your distribution configuration. The defaults are in
[conf/stig.conf](conf/stig.conf).

| Variable | Default | Purpose |
|---|---|---|
| `STIG_ENABLE` | `1` | `0` switches the layer off. `STIG_ENABLE:pn-<image> = "0"` exempts one image |
| `STIG_LOCK_ROOT` | `1` | Lock the root password and refuse root over SSH |
| `STIG_BANNER_FILE` | DoD notice | Absolute path of another logon banner |
| `STIG_NTP_SERVERS` | USNO servers | Time sources |
| `STIG_FIREWALL_LIMIT` | `22/tcp` | Open ports with rate limiting |
| `STIG_FIREWALL_ALLOW` | empty | Other open ports, e.g. `443/tcp 5353/udp` |
| `STIG_DISABLE_USB_STORAGE` | `1` | Block the USB storage driver |
| `STIG_DISABLE_WIRELESS` | `1` | Block all WLAN drivers |
| `STIG_AUDIT_MAIL` | `root` | Receiver of audit and AIDE alerts |
| `STIG_AUDIT_DISK_FULL_ACTION` | `HALT` | `HALT`, `SINGLE` or `SYSLOG` |
| `STIG_AUDIT_REMOTE_SERVER` | empty | Collector for audit records |
| `STIG_AUDIT_OFFLOAD_DIR` | empty | Mount point for the weekly copy of the audit log |
| `STIG_CA_CERTIFICATES` | empty | Absolute paths of PEM files with trusted CAs (DoD PKI) |
| `STIG_SMARTCARD` | `0` | Logon with PIV smart cards |
| `STIG_GNOME` | `0` | GDM/GNOME rules, needs `meta-gnome` |

## What stays open

The layer cannot close these findings. `stig-verify` reports them.

| Rule | What is missing |
|---|---|
| V-260650 (high) | FIPS 140 validated cryptography. That needs a validated kernel and OpenSSL module. The layer does not set `fips=1`, because it would only pretend to comply |
| V-260484 | Encryption at rest depends on partitioning and key storage of your device |
| V-260470 (high) | Protecting the boot loader console (U-Boot or GRUB) is specific to the board |
| V-260593, V-260596 | Mail alerts need an MTA that provides `/usr/lib/sendmail` |
| V-260587, V-260592, V-260580 | Set `STIG_AUDIT_OFFLOAD_DIR`, `STIG_AUDIT_REMOTE_SERVER`, `STIG_CA_CERTIFICATES` |
| V-260573 to V-260579 | Set `STIG_SMARTCARD = "1"`, and provision CA certificates and card mappings |
| V-260548, V-260559, V-260595 | Organizational: temporary accounts, members of group `sudo`, log capacity |

[docs/COVERAGE.md](docs/COVERAGE.md) lists how each of the 180 rules is handled.

## Kernel and boot loader

The kernel options for auditing, AppArmor and the firewall are added to `linux-yocto`
and `linux-stm32mp`. For another kernel recipe, add
[stig.cfg](recipes-kernel/linux/files/stig.cfg) and, with `meta-security`,
[stig-apparmor.cfg](recipes-kernel/linux/files/stig-apparmor.cfg) to it.

Netfilter functions that your kernel builds as modules are installed through
recommendations. If you set `NO_RECOMMENDATIONS = "1"`, add those modules yourself.
Without them the firewall drops all traffic, including SSH.

`audit=1` is added to the kernel command line through `UBOOT_EXTLINUX_KERNEL_ARGS`
(used by OpenSTLinux), `APPEND` and `QB_KERNEL_CMDLINE_APPEND`. If you have your own
boot script or WKS file, add the value of `STIG_KERNEL_CMDLINE` there.

## How it works

| Part | Role |
|---|---|
| `conf/stig.conf` | Settings, and the global build configuration that follows from them |
| `classes/stig-image.bbclass` | Added to every image. Installs `packagegroup-stig`, removes unsafe features, runs the hardening step last |
| `lib/stig/rootfs.py` | The hardening step. Edits files owned by other packages while the root filesystem is assembled |
| `lib/stig/auditrules.py` | Generates audit rules that load on the CPU and match the binaries of the image |
| `recipes-security/stig-config` | Drop-in files for sysctl, sshd, journald, sudo and others |
| `recipes-security/stig-tools` | `stig-verify`, `stig-temp-account`, `stig-audit-offload` |
| `dynamic-layers/` | Parts that need `meta-security`, `meta-gnome` or `meta-st-stm32mp` |

Everything happens at build time. Nothing is downloaded or installed on the target.
Images that define `PACKAGE_INSTALL` themselves (initramfs and the OpenSTLinux
partition images) are not changed.

Tests of the hardening logic run without BitBake:

```bash
python3 -m unittest discover -s tests
```

## License

MIT, see [COPYING.MIT](COPYING.MIT).
