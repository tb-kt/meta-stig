SUMMARY = "PAM module for smart card logon"
DESCRIPTION = "Authenticates users with an X.509 certificate on a PKCS#11 token (PIV, CAC)."
HOMEPAGE = "https://github.com/OpenSC/pam_pkcs11"
SECTION = "libs"
LICENSE = "LGPL-2.1-or-later"
LIC_FILES_CHKSUM = "file://COPYING;md5=7fbc338309ac38fefcd64b04bb903e34"

DEPENDS = "libpam openssl pcsc-lite flex-native"

SRC_URI = "git://github.com/OpenSC/pam_pkcs11.git;protocol=https;branch=master"
SRCREV = "b8dbe6370d36a6a11a466d5f0ee285804103e030"

S = "${WORKDIR}/git"

inherit autotools gettext pkgconfig features_check

REQUIRED_DISTRO_FEATURES = "pam"

EXTRA_OECONF = "--without-curl --without-ldap --without-docbook --with-confdir=${sysconfdir}/pam_pkcs11"

do_install:append() {
    install -D -m 0644 ${B}/etc/pam_pkcs11.conf.example ${D}${sysconfdir}/pam_pkcs11/pam_pkcs11.conf
    # Desktop helper that is not needed for logon
    rm -rf ${D}${nonarch_libdir}/systemd ${D}${systemd_unitdir}
    install -d ${D}${sysconfdir}/pam_pkcs11/cacerts ${D}${sysconfdir}/pam_pkcs11/crls
}

FILES:${PN} += "${base_libdir}/security/*.so ${libdir}/security/*.so ${libdir}/pam_pkcs11/*.so ${datadir}/pam_pkcs11"
FILES:${PN}-dev += "${base_libdir}/security/*.la ${libdir}/security/*.la ${libdir}/pam_pkcs11/*.la"

CONFFILES:${PN} = "${sysconfdir}/pam_pkcs11/pam_pkcs11.conf"

RDEPENDS:${PN} = "bash"
