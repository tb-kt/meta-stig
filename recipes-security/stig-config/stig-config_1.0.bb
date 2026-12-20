SUMMARY = "STIG drop-in configuration"
DESCRIPTION = "Configuration that can be added next to the files of other \
packages. Files owned by other packages are edited by lib/stig/rootfs.py."
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COREBASE}/meta/COPYING.MIT;md5=3da9cfbcb788c80a0384361b4de20420"

SRC_URI = " \
    file://${STIG_BANNER_FILE} \
    file://99-stig-sysctl.conf \
    file://00-stig-sshd.conf \
    file://50-stig-journald.conf \
    file://50-stig-rsyslog.conf \
    file://00-stig-tmpfiles.conf \
    file://50-stig-limits.conf \
    file://50-stig-sudoers \
    file://99-terminal_tmout.sh \
    file://stig-logrotate \
"

S = "${WORKDIR}"

inherit allarch useradd features_check

REQUIRED_DISTRO_FEATURES = "pam systemd"

# V-260509 / V-260510: owner of /var/log/syslog and group of /var/log
USERADD_PACKAGES = "${PN}"
GROUPADD_PARAM:${PN} = "--system syslog"
USERADD_PARAM:${PN} = "--system --no-create-home --home-dir /nonexistent --shell /sbin/nologin --gid syslog syslog"

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    install -D -m 0644 ${WORKDIR}/${STIG_BANNER_FILE} ${D}${datadir}/stig/banner

    install -D -m 0644 ${WORKDIR}/99-stig-sysctl.conf ${D}${sysconfdir}/sysctl.d/99-stig.conf
    install -D -m 0644 ${WORKDIR}/00-stig-sshd.conf ${D}${sysconfdir}/ssh/sshd_config.d/00-stig.conf
    install -D -m 0644 ${WORKDIR}/50-stig-journald.conf ${D}${sysconfdir}/systemd/journald.conf.d/50-stig.conf
    install -D -m 0644 ${WORKDIR}/50-stig-rsyslog.conf ${D}${sysconfdir}/rsyslog.d/50-default.conf
    install -D -m 0644 ${WORKDIR}/stig-logrotate ${D}${sysconfdir}/logrotate.d/stig
    install -D -m 0644 ${WORKDIR}/00-stig-tmpfiles.conf ${D}${sysconfdir}/tmpfiles.d/00-stig.conf
    install -D -m 0644 ${WORKDIR}/50-stig-limits.conf ${D}${sysconfdir}/security/limits.d/50-stig.conf
    install -D -m 0644 ${WORKDIR}/99-terminal_tmout.sh ${D}${sysconfdir}/profile.d/99-terminal_tmout.sh

    install -d -m 0750 ${D}${sysconfdir}/sudoers.d
    install -m 0440 ${WORKDIR}/50-stig-sudoers ${D}${sysconfdir}/sudoers.d/50-stig

    if [ "${STIG_LOCK_ROOT}" = "1" ]; then
        printf '\n# V-260542\nPermitRootLogin no\n' >> ${D}${sysconfdir}/ssh/sshd_config.d/00-stig.conf
    fi

    # pam_unix remember= refuses password changes if this file does not exist
    install -m 0600 /dev/null ${D}${sysconfdir}/security/opasswd

    # V-260469, V-260473
    install -d ${D}${sysconfdir}/systemd/system
    ln -s /dev/null ${D}${sysconfdir}/systemd/system/ctrl-alt-del.target
    ln -s /dev/null ${D}${sysconfdir}/systemd/system/kdump.service

    install -d ${D}${sysconfdir}/modprobe.d
    echo "# Written by meta-stig" > ${D}${sysconfdir}/modprobe.d/stig.conf
    if [ "${STIG_DISABLE_USB_STORAGE}" = "1" ]; then
        # V-260540
        printf 'install usb-storage /bin/false\nblacklist usb-storage\n' >> ${D}${sysconfdir}/modprobe.d/stig.conf
    fi
    if [ "${STIG_DISABLE_WIRELESS}" = "1" ]; then
        # V-260541: every WLAN driver depends on cfg80211
        printf 'install cfg80211 /bin/false\nblacklist cfg80211\n' >> ${D}${sysconfdir}/modprobe.d/stig.conf
    fi
}

FILES:${PN} = "${sysconfdir} ${datadir}/stig"

CONFFILES:${PN} = "${sysconfdir}/security/opasswd"

RDEPENDS:${PN} = "openssh-sshd"
