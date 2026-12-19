SUMMARY = "Site CA certificates (V-260580)"
DESCRIPTION = "Adds the PEM files listed in STIG_CA_CERTIFICATES, e.g. the DoD PKI \
bundle, to the system trust store. Only built if that variable is set."
LICENSE = "CLOSED"

SRC_URI = "${@' '.join('file://' + f for f in d.getVar('STIG_CA_CERTIFICATES').split())}"

S = "${WORKDIR}"

inherit allarch

python __anonymous() {
    files = d.getVar('STIG_CA_CERTIFICATES').split()
    if not files:
        raise bb.parse.SkipRecipe('STIG_CA_CERTIFICATES is not set')
    for f in files:
        if not f.startswith('/'):
            raise bb.parse.SkipRecipe('STIG_CA_CERTIFICATES: %s is not an absolute path' % f)
}

do_configure[noexec] = "1"
do_compile[noexec] = "1"

# update-ca-certificates ignores all but the first certificate of a file, so
# bundles have to be split.
python do_install() {
    import re
    target = d.expand('${D}/usr/local/share/ca-certificates')
    bb.utils.mkdirhier(target)
    count = 0
    for f in d.getVar('STIG_CA_CERTIFICATES').split():
        with open(d.getVar('WORKDIR') + f, encoding='ascii', errors='ignore') as source:
            certs = re.findall(r'-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----', source.read(), re.S)
        if not certs:
            bb.fatal('%s contains no PEM certificate' % f)
        for cert in certs:
            count += 1
            path = '%s/stig-%03d.crt' % (target, count)
            with open(path, 'w') as out:
                out.write(cert + '\n')
            os.chmod(path, 0o644)
}

FILES:${PN} = "/usr/local/share/ca-certificates"

RDEPENDS:${PN} = "ca-certificates"
PACKAGE_WRITE_DEPS += "ca-certificates-native"

pkg_postinst:${PN}() {
    if [ -n "$D" ]; then
        $D${sbindir}/update-ca-certificates --sysroot $D
    else
        ${sbindir}/update-ca-certificates
    fi
}
