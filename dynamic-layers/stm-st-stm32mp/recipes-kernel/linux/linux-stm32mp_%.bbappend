FILESEXTRAPATHS:prepend := "${STIG_LAYERDIR}/recipes-kernel/linux/files:"

# linux-stm32mp merges the files in KERNEL_CONFIG_FRAGMENTS itself
STIG_KERNEL_FRAGMENTS = "stig.cfg ${@bb.utils.contains('DISTRO_FEATURES', 'apparmor', 'stig-apparmor.cfg', '', d)}"
STIG_KERNEL_FRAGMENTS := "${@d.getVar('STIG_KERNEL_FRAGMENTS') if d.getVar('STIG_ENABLE') == '1' else ''}"

SRC_URI:append = " ${@' '.join('file://%s;subdir=fragments' % f for f in d.getVar('STIG_KERNEL_FRAGMENTS').split())}"
KERNEL_CONFIG_FRAGMENTS:append = " ${@' '.join(d.getVar('WORKDIR') + '/fragments/' + f for f in d.getVar('STIG_KERNEL_FRAGMENTS').split())}"
