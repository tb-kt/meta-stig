# Coverage

How meta-stig handles each rule of the Canonical Ubuntu 22.04 LTS STIG, V2R1.

| Status | Rules | Meaning |
|---|---|---|
| Yes | 157 | Applied by default |
| Setting | 15 | Applied once you set the variable |
| Manual | 3 | Needs a decision or review by the administrator |
| Open | 5 | Not solved by this layer |

"Yes" means the layer makes the setting. It is not a statement by an assessor. Run
`stig-verify` on the device to see the result there.

Rules V-260556, V-260557 and V-260582 to V-260586 need `meta-security`.

| Rule | Severity | Requirement | Status | How |
|---|---|---|---|---|
| V-260469 | high | Disable the x86 Ctrl-Alt-Delete key sequence | Yes | `stig-config`: `ctrl-alt-del.target` is masked |
| V-260470 | high | When booted, must require authentication upon booting into single-user and maintenance modes | Open | U-Boot or GRUB console protection is board specific. The root password is locked, so `sulogin` gives no shell |
| V-260471 | medium | Initiate session audits at system startup | Yes | `audit=1` through `STIG_KERNEL_CMDLINE`. Check it if you use your own boot script |
| V-260472 | low | Restrict access to the kernel message buffer | Yes | `stig-config`: `sysctl.d/99-stig.conf` |
| V-260473 | medium | Disable kernel core dumps so that it can fail to a secure state if system initialization fails, shutdown ... | Yes | `stig-config`: `kdump.service` is masked, core dumps are discarded |
| V-260474 | medium | Implement address space layout randomization to protect its memory from unauthorized code execution | Yes | `stig-config`: `sysctl.d/99-stig.conf` |
| V-260475 | medium | Implement nonexecutable data to protect its memory from unauthorized code execution | Yes | Part of ARMv7 with LPAE, ARMv8 and x86-64 |
| V-260476 | low | Be configured so that the Advance Package Tool (APT) prevents the installation of patches, service packs, ... | Yes | `rootfs.py`: `apt.conf.d/99-stig`, only if the image contains APT |
| V-260477 | medium | Be configured so that the Advance Package Tool (APT) removes all software components after updated ... | Yes | `rootfs.py`: `apt.conf.d/99-stig`, only if the image contains APT |
| V-260478 | medium | Have the "libpam-pwquality" package installed | Yes | `packagegroup-stig` |
| V-260479 | low | Have the "chrony" package installed | Yes | `packagegroup-stig` |
| V-260480 | low | Not have the "systemd-timesyncd" package installed | Yes | `stig.conf` builds systemd without timesyncd |
| V-260481 | low | Not have the "ntp" package installed | Yes | `stig-image.bbclass` excludes the packages |
| V-260482 | high | Not have the "rsh-server" package installed | Yes | `stig-image.bbclass` excludes the packages |
| V-260483 | high | Not have the "telnet" package installed | Yes | `stig-image.bbclass` excludes the packages |
| V-260484 | medium | Implement cryptographic mechanisms to prevent unauthorized disclosure and modification of all information ... | Open | Depends on partitioning and key storage of the device |
| V-260485 | medium | Have directories that contain system commands set to a mode of "755" or less permissive | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260486 | medium | Have system commands set to a mode of "755" or less permissive | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260487 | medium | Library files must have mode "755" or less permissive | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260488 | medium | Configure the "/var/log" directory to have mode "755" or less permissive | Yes | `rootfs.py`: `/var/log`, and `tmpfiles.d/00-stig.conf` |
| V-260489 | medium | Generate error messages that provide information necessary for corrective actions without revealing ... | Yes | `rootfs.py`: and rsyslog file modes |
| V-260490 | medium | Generate system journal entries without revealing information that could be exploited by adversaries | Yes | `rootfs.py`: `/etc/tmpfiles.d/systemd.conf` |
| V-260491 | medium | Configure "/var/log/syslog" file with mode "640" or less permissive | Yes | `stig-config`: `rsyslog.d/50-default.conf` |
| V-260492 | medium | Configure audit tools with a mode of "755" or less permissive | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260493 | medium | Have directories that contain system commands owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260494 | medium | Have directories that contain system commands group-owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260495 | medium | Have system commands owned by "root" or a system account | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260496 | medium | Have system commands group-owned by "root" or a system account | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260497 | medium | Library directories must be owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260498 | medium | Library directories must be group-owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260499 | medium | Library files must be owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260500 | medium | Library files must be group-owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260501 | medium | Configure the directories used by the system journal to be owned by "root" | Yes | `rootfs.py`: `/etc/tmpfiles.d/systemd.conf` |
| V-260502 | medium | Configure the directories used by the system journal to be group-owned by "systemd-journal" | Yes | `rootfs.py`: `/etc/tmpfiles.d/systemd.conf` |
| V-260503 | medium | Configure the files used by the system journal to be owned by "root" | Yes | `rootfs.py`: `/etc/tmpfiles.d/systemd.conf` |
| V-260504 | medium | Configure the files used by the system journal to be group-owned by "systemd-journal" | Yes | `rootfs.py`: `/etc/tmpfiles.d/systemd.conf` |
| V-260505 | medium | Be configured so that the "journalctl" command is owned by "root" | Yes | `rootfs.py`: `journalctl` is 0740 root:root |
| V-260506 | medium | Be configured so that the "journalctl" command is group-owned by "root" | Yes | `rootfs.py`: `journalctl` is 0740 root:root |
| V-260507 | medium | Configure audit tools to be owned by "root" | Yes | `rootfs.py`: mode and owner in the root filesystem |
| V-260508 | medium | Configure the "/var/log" directory to be owned by "root" | Yes | `rootfs.py`: `/var/log`, and `tmpfiles.d/00-stig.conf` |
| V-260509 | medium | Configure the "/var/log" directory to be group-owned by "syslog" | Yes | `rootfs.py`: `/var/log`, and `tmpfiles.d/00-stig.conf` |
| V-260510 | medium | Configure "/var/log/syslog" file to be owned by "syslog" | Yes | `stig-config`: `rsyslog.d/50-default.conf` |
| V-260511 | medium | Configure the "/var/log/syslog" file to be group-owned by "adm" | Yes | `stig-config`: `rsyslog.d/50-default.conf` |
| V-260512 | medium | Be configured so that the "journalctl" command is not accessible by unauthorized users | Yes | `rootfs.py`: `journalctl` is 0740 root:root |
| V-260513 | medium | Set a sticky bit on all public directories to prevent unauthorized and unintended information transferred ... | Yes | `rootfs.py`: sticky bit on world-writable directories |
| V-260514 | medium | Have an application firewall installed in order to control remote access methods | Yes | `packagegroup-stig` |
| V-260515 | medium | Enable and run the Uncomplicated Firewall (ufw) | Yes | `rootfs.py`: ufw is enabled and drops incoming connections |
| V-260516 | medium | Have an application firewall enabled | Yes | `rootfs.py`: ufw is enabled and drops incoming connections |
| V-260517 | medium | Configure the Uncomplicated Firewall (ufw) to rate-limit impacted network interfaces | Yes | `rootfs.py`: rate limit for `STIG_FIREWALL_LIMIT` |
| V-260518 | medium | Be configured to prohibit or restrict the use of functions, ports, protocols, and/or services, as defined ... | Yes | `rootfs.py`: ufw is enabled and drops incoming connections |
| V-260519 | low | Must, for networked systems, compare internal information system clocks at least every 24 hours with a ... | Yes | `rootfs.py`: `chrony.conf`, servers from `STIG_NTP_SERVERS` |
| V-260520 | low | Synchronize internal information system clocks to the authoritative time source when the time difference ... | Yes | `rootfs.py`: `chrony.conf`, servers from `STIG_NTP_SERVERS` |
| V-260521 | low | Record time stamps for audit records that can be mapped to Coordinated Universal Time (UTC) | Yes | `rootfs.py`: time zone UTC |
| V-260522 | medium | Be configured to use TCP syncookies | Yes | `stig-config`: `sysctl.d/99-stig.conf` |
| V-260523 | high | Have SSH installed | Yes | `packagegroup-stig` |
| V-260524 | high | Use SSH to protect the confidentiality and integrity of transmitted information | Yes | OpenSSH is installed and enabled |
| V-260525 | medium | Display the Standard Mandatory DOD Notice and Consent Banner before granting any local or remote ... | Yes | `rootfs.py`: `issue` and `issue.net`, text from `STIG_BANNER_FILE` |
| V-260526 | high | Not allow unattended or automatic login via SSH | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260527 | medium | Be configured so that all network connections associated with SSH traffic terminate after becoming ... | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260528 | medium | Be configured so that all network connections associated with SSH traffic are terminated after 10 minutes ... | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260529 | high | Be configured so that remote X connections are disabled, unless to fulfill documented and validated ... | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260530 | medium | SSH daemon must prevent remote hosts from connecting to the proxy display | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260531 | medium | Configure the SSH daemon to use FIPS 140-3-approved ciphers to prevent the unauthorized disclosure of ... | Yes | `stig-config`: `sshd_config.d/00-stig.conf`. The algorithms are the approved ones, the module is not validated (V-260650) |
| V-260532 | medium | Configure the SSH daemon to use Message Authentication Codes (MACs) employing FIPS 140-3-approved ... | Yes | `stig-config`: `sshd_config.d/00-stig.conf`. The algorithms are the approved ones, the module is not validated (V-260650) |
| V-260533 | medium | SSH server must be configured to use only FIPS-validated key exchange algorithms | Yes | `stig-config`: `sshd_config.d/00-stig.conf`. The algorithms are the approved ones, the module is not validated (V-260650) |
| V-260534 | medium | Use strong authenticators in establishing nonlocal maintenance and diagnostic sessions | Yes | `stig-config`: `sshd_config.d/00-stig.conf` |
| V-260535 | medium | Enable the graphical user logon banner to display the Standard Mandatory DOD Notice and Consent Banner ... | Setting | `STIG_GNOME = "1"`. Not applicable without GDM/GNOME, Weston is not covered |
| V-260536 | medium | Display the Standard Mandatory DOD Notice and Consent Banner before granting local access to the system ... | Setting | `STIG_GNOME = "1"`. Not applicable without GDM/GNOME, Weston is not covered |
| V-260537 | medium | Retain a user's session lock until that user reestablishes access using established identification and ... | Setting | `STIG_GNOME = "1"`. Not applicable without GDM/GNOME, Weston is not covered |
| V-260538 | medium | Initiate a graphical session lock after 15 minutes of inactivity | Setting | `STIG_GNOME = "1"`. Not applicable without GDM/GNOME, Weston is not covered |
| V-260539 | high | Disable the x86 Ctrl-Alt-Delete key sequence if a graphical user interface is installed | Setting | `STIG_GNOME = "1"`. Not applicable without GDM/GNOME, Weston is not covered |
| V-260540 | medium | Disable automatic mounting of Universal Serial Bus (USB) mass storage driver | Yes | `stig-config`: `modprobe.d/stig.conf`, `STIG_DISABLE_USB_STORAGE`. A driver built into the kernel is not affected |
| V-260541 | medium | Disable all wireless network adapters | Yes | `stig-config`: `modprobe.d/stig.conf`, `STIG_DISABLE_WIRELESS`. A driver built into the kernel is not affected |
| V-260542 | medium | Prevent direct login into the root account | Yes | `rootfs.py`: root is locked, `STIG_LOCK_ROOT` |
| V-260543 | medium | Uniquely identify interactive users | Yes | `rootfs.py`: the build fails if two accounts share a user id |
| V-260545 | medium | Enforce 24 hours/one day as the minimum password lifetime. Passwords for new users must have a 24 ... | Yes | `rootfs.py`: `login.defs`, `useradd` and the existing accounts |
| V-260546 | medium | Enforce a 60-day maximum password lifetime restriction. Passwords for new users must have a 60-day maximum ... | Yes | `rootfs.py`: `login.defs`, `useradd` and the existing accounts |
| V-260547 | medium | Disable account identifiers (individuals, groups, roles, and devices) after 35 days of inactivity | Yes | `rootfs.py`: `login.defs`, `useradd` and the existing accounts |
| V-260548 | medium | Automatically expire temporary accounts within 72 hours | Manual | `stig-temp-account <user>` sets the 72 hour expiry |
| V-260549 | low | Automatically lock an account until the locked account is released by an administrator when three ... | Yes | `rootfs.py`: PAM, `pam_faillock` and `pam_faildelay` |
| V-260550 | low | Enforce a delay of at least four seconds between logon prompts following a failed logon attempt | Yes | `rootfs.py`: PAM, `pam_faillock` and `pam_faildelay` |
| V-260551 | low | Display the date and time of the last successful account logon upon logon | Yes | `rootfs.py`: PAM, `pam_lastlog` |
| V-260552 | low | Limit the number of concurrent sessions to ten for all accounts and/or account types | Yes | `stig-config`: `limits.d/50-stig.conf` |
| V-260553 | medium | Allow users to directly initiate a session lock for all connection types | Yes | `packagegroup-stig`: `vlock` |
| V-260554 | medium | Automatically exit interactive command shell user sessions after 15 minutes of inactivity | Yes | `stig-config`: `profile.d/99-terminal_tmout.sh` |
| V-260555 | medium | Default filesystem permissions must be defined in such a way that all authenticated users can read and ... | Yes | `rootfs.py`: `login.defs`, `/etc/profile` and the shell files in `/etc/skel` and home directories |
| V-260556 | medium | Have the "apparmor" package installed | Yes | `packagegroup-stig` |
| V-260557 | medium | Be configured to use AppArmor | Yes | `stig.conf` and the kernel fragment. The layer ships no profiles for your applications |
| V-260558 | medium | Require users to reauthenticate for privilege escalation or when changing roles | Yes | `stig-config`: `sudoers.d/50-stig`. `rootfs.py`: removes `NOPASSWD` |
| V-260559 | high | Ensure only users who need access to security functions are part of sudo group | Manual | Review the members of group `sudo` |
| V-260560 | medium | Enforce password complexity by requiring at least one uppercase character be used | Yes | `rootfs.py`: `pwquality.conf` |
| V-260561 | medium | Enforce password complexity by requiring at least one lowercase character be used | Yes | `rootfs.py`: `pwquality.conf` |
| V-260562 | medium | Enforce password complexity by requiring that at least one numeric character be used | Yes | `rootfs.py`: `pwquality.conf` |
| V-260563 | medium | Enforce password complexity by requiring that at least one special character be used | Yes | `rootfs.py`: `pwquality.conf` |
| V-260564 | medium | Prevent the use of dictionary words for passwords | Yes | `rootfs.py`: `pwquality.conf` |
| V-260565 | medium | Enforce a minimum 15-character password length | Yes | `rootfs.py`: `pwquality.conf` |
| V-260566 | medium | Require the change of at least eight characters when passwords are changed | Yes | `rootfs.py`: `pwquality.conf` |
| V-260567 | medium | Be configured so that when passwords are changed or new passwords are established, pwquality must be used | Yes | `rootfs.py`: PAM, `common-password` and `common-auth` |
| V-260569 | medium | Store only encrypted representations of passwords | Yes | `rootfs.py`: PAM, `common-password` and `common-auth` |
| V-260570 | high | Not allow accounts configured with blank or null passwords | Yes | `rootfs.py`: PAM, `common-password` and `common-auth` |
| V-260571 | high | Not have accounts configured with blank or null passwords | Yes | `rootfs.py`: accounts without a password are locked |
| V-260572 | medium | Encrypt all stored passwords with a FIPS 140-3-approved cryptographic hashing algorithm | Yes | `rootfs.py`: `login.defs`. Use SHA-512 hashes in `EXTRA_USERS_PARAMS`, the build warns otherwise |
| V-260573 | medium | Implement multifactor authentication for remote access to privileged accounts in such a way that one of ... | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260574 | medium | Accept personal identity verification (PIV) credentials | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260575 | medium | Implement smart card logins for multifactor authentication for local and network access to privileged and ... | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260576 | medium | Electronically verify personal identity verification (PIV) credentials | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260577 | medium | For PKI-based authentication, must validate certificates by constructing a certification path (which ... | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260578 | medium | For PKI-based authentication, must implement a local cache of revocation data in case of the inability to ... | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260579 | high | Map the authenticated identity to the user or group account for PKI-based authentication | Setting | `STIG_SMARTCARD = "1"`. CA certificates and card mappings have to be provisioned |
| V-260580 | medium | Use DOD PKI-established certificate authorities for verification of the establishment of protected sessions | Setting | `STIG_CA_CERTIFICATES` |
| V-260581 | low | Be configured such that Pluggable Authentication Module (PAM) prohibits the use of cached authentications ... | Yes | `rootfs.py`: only if the image contains SSSD |
| V-260582 | medium | Use a file integrity tool to verify correct operation of all security functions | Yes | `packagegroup-stig` |
| V-260583 | medium | Configure AIDE to perform file integrity checking on the file system | Yes | `stig-aide`: database at first boot, daily check |
| V-260584 | medium | Notify designated personnel if baseline configurations are changed in an unauthorized manner. The file ... | Yes | `stig-aide`: database at first boot, daily check |
| V-260585 | medium | Be configured so that the script that runs each 30 days or less to check file integrity is the default | Yes | `stig-aide`: database at first boot, daily check |
| V-260586 | medium | Use cryptographic mechanisms to protect the integrity of audit tools | Yes | `stig-aide`: SHA-512 of the audit tools |
| V-260587 | low | Have a crontab script running weekly to offload audit events of standalone systems | Setting | `STIG_AUDIT_OFFLOAD_DIR` |
| V-260588 | medium | Be configured to preserve log records from failure events | Yes | rsyslog is installed and enabled |
| V-260589 | medium | Monitor remote access methods | Yes | `stig-config`: `rsyslog.d/50-default.conf`, rotated by `logrotate.d/stig` |
| V-260590 | medium | Have the "auditd" package installed | Yes | `packagegroup-stig` |
| V-260591 | medium | Produce audit records and reports containing information to establish when, where, what type, the source, ... | Yes | auditd is installed and enabled |
| V-260592 | low | Audit event multiplexor must be configured to offload audit logs onto a different system from the system ... | Setting | `STIG_AUDIT_REMOTE_SERVER` |
| V-260593 | low | Alert the information system security officer (ISSO) and system administrator (SA) in the event of an ... | Open | `rootfs.py`: `auditd.conf` is set, but mail needs an MTA with `/usr/lib/sendmail` |
| V-260594 | medium | Shut down by default upon audit failure | Yes | `rootfs.py`: `STIG_AUDIT_DISK_FULL_ACTION` |
| V-260595 | low | Allocate audit record storage capacity to store at least one weeks' worth of audit records, when audit ... | Manual | Size the file system of `/var/log/audit` for your load |
| V-260596 | low | Immediately notify the system administrator (SA) and information system security officer (ISSO) when the ... | Open | `rootfs.py`: `auditd.conf` is set, but mail needs an MTA with `/usr/lib/sendmail` |
| V-260597 | medium | Be configured so that audit log files are not read- or write-accessible by unauthorized users | Yes | `auditd.conf` and `tmpfiles.d/00-stig.conf` |
| V-260598 | medium | Be configured to permit only authorized users ownership of the audit log files | Yes | `auditd.conf` and `tmpfiles.d/00-stig.conf` |
| V-260599 | medium | Permit only authorized groups ownership of the audit log files | Yes | `auditd.conf` and `tmpfiles.d/00-stig.conf` |
| V-260600 | medium | Be configured so that the audit log directory is not write-accessible by unauthorized users | Yes | `auditd.conf` and `tmpfiles.d/00-stig.conf` |
| V-260601 | medium | Be configured so that audit configuration files are not write-accessible by unauthorized users | Yes | `rootfs.py`: mode and owner of `/etc/audit` |
| V-260602 | medium | Permit only authorized accounts to own the audit configuration files | Yes | `rootfs.py`: mode and owner of `/etc/audit` |
| V-260603 | medium | Permit only authorized groups to own the audit configuration files | Yes | `rootfs.py`: mode and owner of `/etc/audit` |
| V-260604 | medium | Generate audit records for successful/unsuccessful uses of the apparmor_parser command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260605 | medium | Generate audit records for successful/unsuccessful uses of the chacl command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260606 | medium | Generate audit records for successful/unsuccessful uses of the chage command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260607 | medium | Generate audit records for successful/unsuccessful uses of the chcon command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260608 | medium | Generate audit records for successful/unsuccessful uses of the chfn command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260609 | medium | Generate audit records for successful/unsuccessful uses of the chsh command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260610 | medium | Generate audit records for successful/unsuccessful uses of the crontab command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260611 | medium | Generate audit records for successful/unsuccessful attempts to use the fdisk command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260612 | medium | Generate audit records for successful/unsuccessful uses of the gpasswd command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260613 | medium | Generate audit records for successful/unsuccessful attempts to use the kmod command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260614 | medium | Generate audit records for successful/unsuccessful attempts to use modprobe command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260615 | medium | Generate audit records for successful/unsuccessful uses of the mount command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260616 | medium | Generate audit records for successful/unsuccessful uses of the newgrp command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260617 | medium | Generate audit records for successful/unsuccessful uses of the pam_timestamp_check command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260618 | medium | Generate audit records for successful/unsuccessful uses of the passwd command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260619 | medium | Generate audit records for successful/unsuccessful uses of the setfacl command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260620 | medium | Generate audit records for successful/unsuccessful uses of the ssh-agent command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260621 | medium | Generate audit records for successful/unsuccessful uses of the ssh-keysign command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260622 | medium | Generate audit records for successful/unsuccessful uses of the su command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260623 | medium | Generate audit records for successful/unsuccessful uses of the sudo command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260624 | medium | Generate audit records for successful/unsuccessful uses of the sudoedit command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260625 | medium | Generate audit records for successful/unsuccessful uses of the umount command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260626 | medium | Generate audit records for successful/unsuccessful uses of the unix_update command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260627 | medium | Generate audit records for successful/unsuccessful uses of the usermod command | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260628 | medium | Generate audit records for all account creations, modifications, disabling, and termination events that ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260629 | medium | Generate audit records for all account creations, modifications, disabling, and termination events that ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260630 | medium | Generate audit records for all account creations, modifications, disabling, and termination events that ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260631 | medium | Generate audit records for all account creations, modifications, disabling, and termination events that ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260632 | medium | Generate audit records for all account creations, modifications, disabling, and termination events that ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260633 | medium | Generate audit records for successful/unsuccessful uses of the chmod, fchmod, and fchmodat system calls | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260634 | medium | Generate audit records for successful/unsuccessful uses of the chown, fchown, fchownat, and lchown system ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260635 | medium | Generate audit records for successful/unsuccessful uses of the creat, open, openat, open_by_handle_at, ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260636 | medium | Generate audit records for successful/unsuccessful uses of the delete_module system call | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260637 | medium | Generate audit records for successful/unsuccessful uses of the init_module and finit_module system calls | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260638 | medium | Generate audit records for any use of the setxattr, fsetxattr, lsetxattr, removexattr, fremovexattr, and ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260639 | medium | Generate audit records for any successful/unsuccessful use of unlink, unlinkat, rename, renameat, and ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260640 | medium | Generate audit records for all events that affect the systemd journal files | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260641 | medium | Generate audit records for the /var/log/btmp file | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260642 | medium | Generate audit records for the /var/log/wtmp file | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260643 | medium | Generate audit records for the /var/run/utmp file | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260644 | medium | Generate audit records for the use and modification of faillog file | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260645 | medium | Generate audit records for the use and modification of the lastlog file | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260646 | medium | Generate audit records when successful/unsuccessful attempts to modify the /etc/sudoers file occur | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260647 | medium | Generate audit records when successful/unsuccessful attempts to modify the /etc/sudoers.d directory occur | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260648 | medium | Prevent all software from executing at higher privilege levels than users executing the software and the ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260649 | medium | Generate audit records for privileged activities, nonlocal maintenance, diagnostic sessions and other ... | Yes | `auditrules.py`. Commands that are not in the image are marked `NOT-APPLICABLE` |
| V-260650 | high | Implement NIST FIPS-validated cryptography to protect classified information and for the following: To ... | Open | Needs a FIPS 140 validated kernel and OpenSSL module |
