SUMMARY = "STIG policy for GDM and GNOME (V-260535 .. V-260539)"
DESCRIPTION = "Installed if STIG_GNOME is 1. System-wide dconf defaults with locks, \
because gsettings would only change the settings of the user running it."
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COREBASE}/meta/COPYING.MIT;md5=3da9cfbcb788c80a0384361b4de20420"

FILESEXTRAPATHS:append := ":${STIG_LAYERDIR}/recipes-security/stig-config/files"

SRC_URI = " \
    file://${STIG_BANNER_FILE} \
    file://00-stig-session \
    file://00-stig-locks \
"

S = "${WORKDIR}"

inherit allarch

do_configure[noexec] = "1"
do_compile[noexec] = "1"

python do_install() {
    import shutil
    root = d.expand('${D}${sysconfdir}/dconf')
    work = d.getVar('WORKDIR')
    for path in ('profile', 'db/gdm.d', 'db/local.d/locks'):
        bb.utils.mkdirhier(os.path.join(root, path))

    def write(path, text):
        with open(os.path.join(root, path), 'w') as f:
            f.write(text)

    with open(os.path.join(work, d.getVar('STIG_BANNER_FILE').lstrip('/'))) as f:
        banner = f.read().strip()
    banner = banner.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')
    write('db/gdm.d/00-stig-banner',
          "# V-260535, V-260536\n[org/gnome/login-screen]\nbanner-message-enable=true\nbanner-message-text='%s'\n" % banner)
    write('profile/gdm', 'user-db:user\nsystem-db:gdm\nfile-db:/usr/share/gdm/greeter-dconf-defaults\n')
    write('profile/user', 'user-db:user\nsystem-db:local\n')
    shutil.copy(os.path.join(work, '00-stig-session'), os.path.join(root, 'db/local.d/00-stig'))
    shutil.copy(os.path.join(work, '00-stig-locks'), os.path.join(root, 'db/local.d/locks/00-stig'))
}

FILES:${PN} = "${sysconfdir}/dconf"

RDEPENDS:${PN} = "dconf"

pkg_postinst_ontarget:${PN}() {
    dconf update
}
