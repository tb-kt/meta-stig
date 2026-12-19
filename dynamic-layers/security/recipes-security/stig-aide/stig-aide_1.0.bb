SUMMARY = "AIDE policy and daily integrity check (V-260582 .. V-260586)"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COREBASE}/meta/COPYING.MIT;md5=3da9cfbcb788c80a0384361b4de20420"

SRC_URI = " \
    file://aide.conf \
    file://stig-aide \
    file://stig-aide-init.service \
    file://stig-aide-check.service \
    file://stig-aide-check.timer \
"

S = "${WORKDIR}"

inherit allarch systemd features_check

REQUIRED_DISTRO_FEATURES = "systemd"

SYSTEMD_SERVICE:${PN} = "stig-aide-init.service stig-aide-check.timer"

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    # @AUDIT_TOOLS@ is replaced when the image is assembled, see lib/stig/rootfs.py
    install -D -m 0600 ${WORKDIR}/aide.conf ${D}${sysconfdir}/aide/aide.conf
    install -d ${D}${sysconfdir}/default
    printf 'SILENTREPORTS=no\nmail_to=%s\n' '${STIG_AUDIT_MAIL}' > ${D}${sysconfdir}/default/aide
    install -D -m 0750 ${WORKDIR}/stig-aide ${D}${sbindir}/stig-aide
    install -d -m 0700 ${D}${localstatedir}/lib/aide
    install -d ${D}${systemd_system_unitdir}
    install -m 0644 ${WORKDIR}/stig-aide-*.service ${WORKDIR}/stig-aide-*.timer ${D}${systemd_system_unitdir}
}

FILES:${PN} += "${systemd_system_unitdir}"

RDEPENDS:${PN} = "aide util-linux-logger"
