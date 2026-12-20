SUMMARY = "Packages required by the Canonical Ubuntu 22.04 LTS STIG (V2R1)"
DESCRIPTION = "Installed into every image by stig-image.bbclass, which also applies \
the settings that cannot be shipped as a package."
LICENSE = "MIT"

# Depends on DISTRO_FEATURES and STIG_* settings
PACKAGE_ARCH = "${TUNE_PKGARCH}"

inherit packagegroup features_check

# Without PAM or systemd most of the rules cannot be implemented. ufw needs ipv6.
REQUIRED_DISTRO_FEATURES = "pam systemd ipv6"

STIG_HAVE_SECURITY_LAYER = "${@bb.utils.contains('BBFILE_COLLECTIONS', 'security', '1', '0', d)}"

RDEPENDS:${PN} = " \
    stig-config \
    stig-tools \
    acl \
    audispd-plugins \
    auditd \
    bash \
    ca-certificates \
    chrony \
    chronyc \
    coreutils \
    kmod \
    libpwquality \
    openssh \
    pam-plugin-faildelay \
    pam-plugin-faillock \
    pam-plugin-lastlog \
    pam-plugin-limits \
    pam-plugin-loginuid \
    pam-plugin-umask \
    rsyslog \
    shadow \
    sudo \
    ufw \
    util-linux-mount \
    util-linux-umount \
    vlock \
    ${@bb.utils.contains('STIG_SMARTCARD', '1', 'pam-pkcs11 opensc', '', d)} \
    ${@'stig-ca-certificates' if d.getVar('STIG_CA_CERTIFICATES').strip() else ''} \
    ${@bb.utils.contains('STIG_GNOME', '1', 'stig-config-gnome', '', d)} \
    ${@'stig-aide' if d.getVar('STIG_HAVE_SECURITY_LAYER') == '1' else ''} \
    ${@'apparmor' if d.getVar('STIG_HAVE_SECURITY_LAYER') == '1' and bb.utils.contains('DISTRO_FEATURES', 'apparmor', True, False, d) else ''} \
"

# Everything the rules of ufw need, for kernels that build netfilter as modules.
# Without them ufw.service fails and all traffic is dropped. Recommendations are
# ignored if the kernel has the function built in.
RRECOMMENDS:${PN} = " \
    kernel-module-ip-tables \
    kernel-module-ip6-tables \
    kernel-module-ip6t-reject \
    kernel-module-ip6t-rt \
    kernel-module-ip6table-filter \
    kernel-module-ipt-reject \
    kernel-module-iptable-filter \
    kernel-module-nf-conntrack \
    kernel-module-nf-log-syslog \
    kernel-module-xt-addrtype \
    kernel-module-xt-conntrack \
    kernel-module-xt-hl \
    kernel-module-xt-limit \
    kernel-module-xt-log \
    kernel-module-xt-multiport \
    kernel-module-xt-recent \
    kernel-module-xt-state \
"
