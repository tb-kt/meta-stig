#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Tests for lib/stig. No BitBake and no root needed:

    python3 -m unittest discover -s tests
"""

import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from stig import auditrules, rootfs  # noqa: E402

CONFIG = {'STIG_LOCK_ROOT': '1', 'STIG_NTP_SERVERS': 'ntp1.example ntp2.example',
          'STIG_FIREWALL_LIMIT': '22/tcp', 'STIG_FIREWALL_ALLOW': '443/tcp',
          'STIG_AUDIT_MAIL': 'root', 'STIG_AUDIT_DISK_FULL_ACTION': 'HALT',
          'STIG_AUDIT_REMOTE_SERVER': '', 'STIG_SMARTCARD': '0', 'TARGET_ARCH': 'aarch64'}

# conf/user.rules and conf/user6.rules of ufw 0.36.1
UFW = """\
*filter
:ufw-user-input - [0:0]
:ufw-user-output - [0:0]
:ufw-user-forward - [0:0]
:ufw-user-limit - [0:0]
:ufw-user-limit-accept - [0:0]
### RULES ###
-A ufw-user-limit -m limit --limit 3/minute -j LOG --log-prefix "[UFW LIMIT BLOCK] "
-A ufw-user-limit -j REJECT
-A ufw-user-limit-accept -j ACCEPT
COMMIT
"""

UFW6 = """\
*filter
:ufw6-user-input - [0:0]
:ufw6-user-output - [0:0]
:ufw6-user-forward - [0:0]
### RULES ###
COMMIT
"""

FILES = {
    '/usr/share/stig/banner': 'BANNER\n',
    '/etc/login.defs': '# PASS_MAX_DAYS is documented here\nPASS_MAX_DAYS\t99999\nUMASK\t\t022\n',
    '/etc/default/useradd': 'GROUP=100\nINACTIVE=-1\n',
    '/etc/profile': 'if true; then\n\tumask 002\nfi\numask 022\n',
    '/etc/skel/.bashrc': '# umask 022 is the default\numask 022\nalias l=ls\n',
    '/etc/security/pwquality.conf': '# minlen = 8\n',
    '/etc/security/faillock.conf': '# deny = 3\n',
    '/etc/pam.d/common-auth': 'auth [success=1 default=ignore] pam_unix.so nullok_secure\n',
    '/etc/pam.d/common-password': 'password [success=1 default=ignore] pam_unix.so sha512\n',
    '/etc/pam.d/common-session': 'session required pam_unix.so\n',
    '/etc/pam.d/login': 'auth include common-auth\nsession optional pam_lastlog.so\n',
    '/etc/pam.d/vendor': 'auth required pam_unix.so nullok try_first_pass\n# nullok\n',
    '/etc/ssh/sshd_config': 'PermitEmptyPasswords yes\nInclude /etc/ssh/sshd_config.d/*.conf\n',
    '/etc/ssh/sshd_config.d/00-stig.conf': '',
    '/etc/sudoers': 'root ALL=(ALL:ALL) ALL\nDefaults:x !authenticate\n',
    '/etc/sudoers.d/vendor': 'weston ALL=(ALL) NOPASSWD: /usr/bin/apt-get\n',
    '/etc/chrony.conf': 'pool pool.example iburst\nmakestep 1.0 3\ndriftfile /var/lib/chrony/drift\n',
    '/etc/rsyslog.conf': '$FileOwner root\n$FileGroup adm\n',
    '/etc/logrotate.d/logrotate.rsyslog': '\t\t/usr/bin/pkill -HUP rsyslogd 2> /dev/null || true\n',
    '/etc/ufw/ufw.conf': 'ENABLED=no\n',
    '/etc/ufw/user.rules': UFW,
    '/etc/ufw/user6.rules': UFW6,
    '/etc/default/ufw': 'DEFAULT_INPUT_POLICY="ACCEPT"\n',
    '/etc/audit/auditd.conf': 'space_left = 75\nadmin_space_left = 50\ndisk_full_action = SUSPEND\n',
    '/etc/audit/rules.d/audit.rules': '## comment\n-D\n-b 8192\n-f 1\n',
    '/etc/audit/audit.rules': '',
    '/etc/passwd': 'root:x:0:0::/root:/bin/sh\nadmin:x:1000:1000::/home/admin:/bin/sh\n'
                   'weston:x:1001:1001::/home/weston:/bin/sh\n',
    '/etc/group': 'root:x:0:\nadm:x:4:\nsyslog:x:990:\nsudo:x:27:admin\n',
    '/etc/shadow': 'root::15000:0:99999:7:::\nadmin:$6$s$h:15000:0:99999:7:::\nweston::15000:0:99999:7:::\n',
    '/usr/lib/systemd/system/serial-getty@.service':
        '[Service]\nExecStart=-/sbin/agetty -8 --autologin root -L --keep-baud %I 115200 $TERM\n',
    '/usr/lib/libfoo.so.1': '',
    '/var/log/old.log': '',
    '/usr/lib/tmpfiles.d/systemd.conf':
        'd /run/lock 0755 root root - -\n'
        'z /run/log/journal 2755 root systemd-journal - -\n'
        'Z /run/log/journal/%m ~2750 root systemd-journal - -\n'
        'a+ /run/log/journal - - - - d:group:adm:r-x\n'
        'z /var/log/journal 2755 root systemd-journal - -\n'
        'z /var/log/journal/%m 2755 root systemd-journal - -\n'
        'z /var/log/journal/%m/system.journal 0640 root systemd-journal - -\n',
}
COMMANDS = ['sudo', 'kmod', 'passwd.shadow', 'journalctl', 'busybox', 'auditctl']
MODULES = ['deny', 'faildelay', 'faillock', 'lastlog', 'limits', 'loginuid', 'permit', 'pwquality', 'unix']


class RootfsTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        for path, text in FILES.items():
            self.put(path, text)
        for c in COMMANDS:
            self.put('/usr/bin/' + c, '', 0o755)
        for m in MODULES:
            self.put('/usr/lib/security/pam_%s.so' % m, '')
        for name, target in (('sudoedit', 'sudo'), ('modprobe', '/usr/bin/kmod'), ('mount', 'busybox'),
                             ('passwd', '/usr/bin/passwd.shadow')):
            os.symlink(target, self.root + '/usr/bin/' + name)
        os.symlink('usr/bin', self.root + '/bin')       # merged /usr
        os.symlink('usr/lib', self.root + '/lib')
        os.makedirs(self.root + '/srv/public')
        os.chmod(self.root + '/srv/public', 0o777)
        os.chmod(self.root + '/usr/lib/libfoo.so.1', 0o666)
        patcher = mock.patch('os.chown')
        self.chown = patcher.start()
        self.addCleanup(patcher.stop)

    def put(self, path, text, mode=0o644):
        host = self.root + path
        os.makedirs(os.path.dirname(host), exist_ok=True)
        with open(host, 'w') as f:
            f.write(text)
        os.chmod(host, mode)

    def get(self, path):
        with open(self.root + path) as f:
            return f.read()

    def mode(self, path):
        return os.stat(self.root + path).st_mode & 0o7777

    def harden(self, **config):
        return rootfs.harden(self.root, dict(CONFIG, **config))

    def test_options(self):
        self.assertEqual(self.harden(), [])
        self.assertIn('PASS_MAX_DAYS\t60\n', self.get('/etc/login.defs'))
        self.assertIn('# PASS_MAX_DAYS is documented', self.get('/etc/login.defs'))
        self.assertEqual(self.get('/etc/profile'), 'if true; then\n\tumask 077\nfi\numask 077\n')
        self.assertEqual(self.get('/etc/skel/.bashrc'), '# umask 022 is the default\numask 077\nalias l=ls\n')
        self.assertIn('\nminlen = 15\n', self.get('/etc/security/pwquality.conf'))
        self.assertEqual(self.get('/etc/issue'), 'BANNER\n')
        conf = self.get('/etc/audit/auditd.conf')
        self.assertIn('space_left = 25%\n', conf)
        self.assertIn('admin_space_left = 10%\n', conf)
        self.assertEqual(conf.count('disk_full_action'), 1)

    def test_idempotent(self):
        def snapshot():
            return {p: self.get(p) for p in FILES}
        self.harden()
        first = snapshot()
        self.harden()
        second = snapshot()
        for path in first:
            if path != '/etc/chrony.conf':
                self.assertEqual(first[path], second[path], path)

    def test_pam(self):
        self.harden()
        auth = [l.split() for l in self.get('/etc/pam.d/common-auth').splitlines() if not l.startswith('#')]
        # success=1 of pam_unix has to land on authsucc, behind authfail
        order = [' '.join(l) for l in auth]
        unix = next(i for i, l in enumerate(order) if 'pam_unix.so' in l)
        self.assertIn('authfail', order[unix + 1])
        self.assertIn('authsucc', order[unix + 2])
        self.assertIn('pam_deny.so', order[unix + 3])
        self.assertIn('pam_permit.so', order[unix + 4])
        self.assertEqual(self.get('/etc/pam.d/vendor'),
                         'auth required pam_unix.so try_first_pass\n# nullok\n')
        login = self.get('/etc/pam.d/login')
        self.assertTrue(login.startswith('session    required   pam_lastlog.so showfailed\n'))
        self.assertEqual(login.count('pam_lastlog'), 1)

    def test_smartcard_jump(self):
        self.put('/usr/lib/security/pam_pkcs11.so', '')
        self.put('/etc/pam_pkcs11/pam_pkcs11.conf', '  cert_policy = ca;\nuse_mappers = digest, cn;\n')
        self.harden(STIG_SMARTCARD='1')
        order = [l for l in self.get('/etc/pam.d/common-auth').splitlines() if not l.startswith('#')]
        card = next(i for i, l in enumerate(order) if 'pam_pkcs11.so' in l)
        self.assertIn('success=2', order[card])
        self.assertIn('authsucc', order[card + 3])
        self.assertIn('  cert_policy = ca,signature,ocsp_on,crl_auto;\n', self.get('/etc/pam_pkcs11/pam_pkcs11.conf'))

    def test_missing_pam_module_stops_build(self):
        os.remove(self.root + '/usr/lib/security/pam_faillock.so')
        with self.assertRaisesRegex(rootfs.StigError, 'pam_faillock.so'):
            self.harden()

    def test_accounts(self):
        self.harden()
        self.assertEqual(self.get('/etc/shadow'),
                         'root:!*:15000:0:99999:7:::\nadmin:$6$s$h:0:1:60:7:35::\nweston:!:15000:0:99999:7:::\n')

    def test_lockout_warning(self):
        self.put('/etc/group', FILES['/etc/group'].replace('admin', ''))
        self.assertTrue(any('nobody can administer' in w for w in self.harden()))
        self.assertFalse(any('nobody can administer' in w for w in self.harden(STIG_LOCK_ROOT='0')))

    def test_duplicate_uid(self):
        self.put('/etc/passwd', FILES['/etc/passwd'] + 'toor:x:0:0::/root:/bin/sh\n')
        with self.assertRaisesRegex(rootfs.StigError, 'share uid 0'):
            self.harden()

    def test_access(self):
        self.harden()
        self.assertEqual(self.get('/etc/sudoers.d/vendor'), 'weston ALL=(ALL) /usr/bin/apt-get\n')
        self.assertNotRegex(self.get('/etc/sudoers'), r'(?m)^[^#]*!authenticate')
        self.assertTrue(self.get('/etc/ssh/sshd_config').startswith('Include '))
        self.assertIn('agetty -8 -L --keep-baud', self.get('/usr/lib/systemd/system/serial-getty@.service'))

    def test_chrony(self):
        self.harden()
        text = self.get('/etc/chrony.conf')
        self.assertIn('#pool pool.example', text)
        self.assertIn('server ntp1.example iburst maxpoll 16\n', text)
        self.assertEqual(re.findall(r'(?m)^makestep.*', text), ['makestep 1 1'])

    def test_logrotate(self):
        self.harden()
        self.assertEqual(self.get('/etc/logrotate.d/logrotate.rsyslog'),
                         '\t\tsystemctl kill -s HUP rsyslog.service 2> /dev/null || true\n')

    def test_firewall(self):
        self.harden()
        v4, v6 = self.get('/etc/ufw/user.rules'), self.get('/etc/ufw/user6.rules')
        self.assertIn('### tuple ### limit tcp 22 0.0.0.0/0 any 0.0.0.0/0 in\n', v4)
        self.assertIn('-A ufw6-user-input -p tcp --dport 443 -j ACCEPT\n', v6)
        self.assertTrue(v4.endswith('-A ufw-user-limit-accept -j ACCEPT\nCOMMIT\n'))
        for text in (v4, v6):       # every chain that is used is declared
            self.assertEqual(set(re.findall(r'(?m)^-A (\S+)', text)) - set(re.findall(r'(?m)^:(\S+)', text)), set())
            self.assertEqual(text.count('-user-limit - ['), 1)
        with self.assertRaisesRegex(rootfs.StigError, 'STIG_FIREWALL_ALLOW'):
            self.harden(STIG_FIREWALL_ALLOW='https')

    def test_journal(self):
        self.harden()
        lines = self.get('/etc/tmpfiles.d/systemd.conf').splitlines()[1:]
        self.assertEqual(lines[0], 'd /run/lock 0755 root root - -')
        self.assertIn('Z /run/log/journal/%m ~2640 root systemd-journal - -', lines)
        self.assertEqual([l for l in lines if l.startswith('a') or '275' in l], [])
        self.assertIn('z /var/log/journal/%m/system.journal 0640 root systemd-journal - -', lines)

    def test_permissions(self):
        self.harden()
        self.assertEqual(self.mode('/srv/public'), 0o1777)
        self.assertEqual(self.mode('/usr/lib/libfoo.so.1'), 0o644)
        self.assertEqual(self.mode('/usr/bin/journalctl'), 0o740)
        self.assertEqual(self.mode('/var/log/old.log'), 0o640)
        self.assertEqual(self.mode('/etc/audit/rules.d/stig.rules'), 0o640)

    def test_symlinks_stay_in_rootfs(self):
        os.symlink('/../../etc/passwd', self.root + '/etc/link')
        fs = rootfs.Rootfs(self.root, CONFIG, lambda m: None)
        self.assertEqual(fs.resolve('/etc/link'), '/etc/passwd')


class AuditRulesTest(unittest.TestCase):
    def rules(self, arch, commands=None):
        find = (lambda n: '/usr/bin/' + n) if commands is None else commands.get
        return auditrules.generate(arch, find, lambda p: True)

    def test_every_rule_id_is_listed(self):
        for arch in ('aarch64', 'arm', 'x86_64', 'sparc'):
            text = self.rules(arch)
            for i in range(260604, 260650):
                self.assertEqual(len(re.findall(r'(?m)^# V-%d ' % i, text)), 1, (arch, i))

    def test_no_b64_on_32bit(self):
        self.assertNotIn('arch=b64', self.rules('arm'))
        self.assertIn('arch=b32', self.rules('arm'))

    def test_no_legacy_syscalls_on_aarch64(self):
        for line in self.rules('aarch64').splitlines():
            if 'arch=b64' in line:
                calls = set(re.search(r'-S (\S+)', line).group(1).split(','))
                self.assertFalse(calls & auditrules.NOT_GENERIC, line)

    def test_aliases_do_not_duplicate_rules(self):
        text = self.rules('arm', {'sudo': '/usr/bin/sudo', 'sudoedit': '/usr/bin/sudo',
                                  'kmod': '/usr/bin/kmod', 'modprobe': '/usr/bin/kmod'})
        self.assertIn('# V-260624 COVERED-BY V-260623', text)
        self.assertIn('# V-260614 COVERED-BY V-260613', text)
        active = [l for l in text.splitlines() if l.startswith('-')]
        self.assertEqual(len(active), len(set(active)))

    def test_merge(self):
        self.assertEqual(auditrules.merge(['# c\n-w /a -p x\n-D\n-b 1\n', '-e 1\n\n-b 2\n-w /b -p x\n']),
                         '## This file is automatically generated from /etc/audit/rules.d\n'
                         '-D\n-b 2\n\n-w /a -p x\n-w /b -p x\n-e 1\n')


if __name__ == '__main__':
    unittest.main()
