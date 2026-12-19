# V-260551: pam_lastlog is no longer built by default since Linux-PAM 1.5.3
EXTRA_OECONF:append = "${@' --enable-lastlog' if d.getVar('STIG_ENABLE') == '1' else ''}"
