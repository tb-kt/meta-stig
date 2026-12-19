SUMMARY = "STIG compliance check and helper scripts"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COREBASE}/meta/COPYING.MIT;md5=3da9cfbcb788c80a0384361b4de20420"

SRC_URI = " \
    file://stig-verify \
    file://stig-temp-account \
    file://stig-audit-offload \
    file://stig-audit-offload.service \
    file://stig-audit-offload.timer \
"

S = "${WORKDIR}"

inherit allarch systemd features_check

REQUIRED_DISTRO_FEATURES = "systemd"

SYSTEMD_SERVICE:${PN} = "stig-audit-offload.timer"
SYSTEMD_AUTO_ENABLE = "${@'enable' if d.getVar('STIG_AUDIT_OFFLOAD_DIR').strip() else 'disable'}"

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    for script in stig-verify stig-temp-account stig-audit-offload; do
        install -D -m 0750 ${WORKDIR}/$script ${D}${sbindir}/$script
    done
    install -d ${D}${systemd_system_unitdir}
    install -m 0644 ${WORKDIR}/stig-audit-offload.service ${WORKDIR}/stig-audit-offload.timer ${D}${systemd_system_unitdir}
    install -d ${D}${sysconfdir}/default
    echo 'OFFLOAD_DIR="${STIG_AUDIT_OFFLOAD_DIR}"' > ${D}${sysconfdir}/default/stig-audit-offload
}

FILES:${PN} += "${systemd_system_unitdir}"

# stig-verify relies on "find -perm /mode" and "stat -c"
RDEPENDS:${PN} = "coreutils findutils grep sed shadow tar util-linux-mountpoint"
