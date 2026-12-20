FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

# AppArmor is enabled by meta-security through its own kernel feature.
SRC_URI:append = "${@' file://stig.cfg' if d.getVar('STIG_ENABLE') == '1' else ''}"
