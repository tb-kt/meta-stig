# Applies the STIG to an image. Added to IMAGE_CLASSES by conf/stig.conf, so an
# image recipe does not have to inherit it.
#
# Images that set PACKAGE_INSTALL themselves (initramfs images, the OpenSTLinux
# bootfs/vendorfs/userfs partition images) never receive packagegroup-stig and
# are left alone.

IMAGE_INSTALL:append = "${@' packagegroup-stig' if d.getVar('STIG_ENABLE') == '1' else ''}"

# Development features that hand out unauthenticated root access, and dropbear,
# which conflicts with the OpenSSH server the STIG is written for.
STIG_FORBIDDEN_IMAGE_FEATURES = "debug-tweaks empty-root-password allow-empty-password allow-root-login serial-autologin-root ssh-server-dropbear"
IMAGE_FEATURES:remove = "${@d.getVar('STIG_FORBIDDEN_IMAGE_FEATURES') if d.getVar('STIG_ENABLE') == '1' else ''}"

# V-260481, V-260482, V-260483
STIG_FORBIDDEN_PACKAGES = "ntp ntpd rsh-server netkit-rsh-server netkit-telnet-server inetutils-telnetd inetutils-rshd inetutils-rlogind inetutils-rexecd"
PACKAGE_EXCLUDE:append = "${@' ' + d.getVar('STIG_FORBIDDEN_PACKAGES') if d.getVar('STIG_ENABLE') == '1' else ''}"

STIG_ROOTFS_VARS = "STIG_LOCK_ROOT STIG_NTP_SERVERS STIG_FIREWALL_LIMIT STIG_FIREWALL_ALLOW \
    STIG_AUDIT_MAIL STIG_AUDIT_DISK_FULL_ACTION STIG_AUDIT_REMOTE_SERVER STIG_SMARTCARD TARGET_ARCH"

python stig_harden_rootfs() {
    import stig.rootfs
    config = {v: (d.getVar(v) or '').strip() for v in d.getVar('STIG_ROOTFS_VARS').split()}
    try:
        warnings = stig.rootfs.harden(d.getVar('IMAGE_ROOTFS'), config, note=bb.note)
    except stig.rootfs.StigError as e:
        bb.fatal('meta-stig: %s' % e)
    for w in warnings:
        bb.warn('meta-stig: %s' % w)
}
stig_harden_rootfs[vardeps] += "${STIG_ROOTFS_VARS}"

python __anonymous() {
    if d.getVar('STIG_ENABLE') != '1':
        return
    if 'packagegroup-stig' not in (d.getVar('PACKAGE_INSTALL') or '').split():
        return
    # Added here rather than with :append so that it runs after everything the
    # image recipe or extrausers.bbclass queues, e.g. functions that blank passwords.
    d.appendVar('ROOTFS_POSTPROCESS_COMMAND', ' stig_harden_rootfs ')
}
