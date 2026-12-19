#
# SPDX-License-Identifier: MIT
#
"""Apply the STIG settings that live in files owned by other packages.

Drop-in files are shipped by the stig-config recipe. Everything else (login.defs,
the PAM stack, auditd.conf, accounts, permissions, ...) is edited here, once, when
the root filesystem is assembled. Nothing is installed or changed on the target.

The module only uses the standard library and takes the rootfs as an argument, so
it can be exercised without BitBake (see tests/).
"""

import glob
import os
import re
import stat

from stig import auditrules


class StigError(Exception):
    """The image cannot be hardened; the build must stop."""


TEMPLATES = '/usr/share/stig'

COMMAND_DIRS = ['/bin', '/sbin', '/usr/bin', '/usr/sbin', '/usr/local/bin', '/usr/local/sbin']
LIBEXEC_DIRS = ['/usr/libexec', '/usr/libexec/openssh', '/usr/lib/openssh', '/usr/lib/ssh']
LIBRARY_DIRS = ['/lib', '/lib32', '/lib64', '/usr/lib', '/usr/lib32', '/usr/lib64']
# A rule on one of these would record every command, not the one asked for.
MULTICALL = {'busybox', 'busybox.suid', 'busybox.nosuid', 'toybox', 'coreutils'}
AUDIT_TOOLS = ['auditctl', 'auditd', 'ausearch', 'aureport', 'autrace', 'augenrules']

PAM_AUTH = """\
# Written by meta-stig: V-260549, V-260550, V-260570{smartcard_ids}
auth	required			pam_faildelay.so delay=4000000
auth	required			pam_faillock.so preauth
{smartcard}auth	[success=1 default=ignore]	pam_unix.so
auth	[default=die]			pam_faillock.so authfail
# Not "sufficient": that would also skip whatever the service lists after its
# "include common-auth", e.g. the pam_wheel check of sudo.
auth	[success=1 default=ignore]	pam_faillock.so authsucc
auth	requisite			pam_deny.so
auth	required			pam_permit.so
"""

PAM_PASSWORD = """\
# Written by meta-stig: V-260567, V-260569, V-260570
password	requisite			pam_pwquality.so retry=3
password	[success=1 default=ignore]	pam_unix.so use_authtok sha512 shadow remember=5 rounds=5000
password	requisite			pam_deny.so
password	required			pam_permit.so
"""


class Rootfs:
    def __init__(self, root, config, note):
        self.root = os.path.realpath(root)
        self.config = config
        self.note = note
        self.warnings = []
        self.users = self._ids('/etc/passwd')
        self.groups = self._ids('/etc/group')

    # -- path helpers --------------------------------------------------------

    def resolve(self, path):
        """Follow symlinks as the target would; returns a target path."""
        parts = [p for p in path.split('/') if p]
        done, hops = '', 0
        while parts:
            part = parts.pop(0)
            if part == '.':
                continue
            if part == '..':
                done = os.path.dirname(done.rstrip('/')).rstrip('/')
                continue
            host = self.root + done + '/' + part
            if os.path.islink(host):
                hops += 1
                if hops > 40:
                    raise StigError('symlink loop at %s' % path)
                target = os.readlink(host)
                if target.startswith('/'):
                    done = ''
                parts = [p for p in target.split('/') if p] + parts
            else:
                done += '/' + part
        return done or '/'

    def host(self, path):
        return self.root + self.resolve(path)

    def exists(self, path):
        return os.path.exists(self.host(path))

    def read(self, path):
        with open(self.host(path), encoding='utf-8', errors='surrogateescape') as f:
            return f.read()

    def write(self, path, text, mode=None):
        """Write a file. Existing files keep their mode unless one is given."""
        host = self.host(path)
        if not os.path.exists(host):
            os.makedirs(os.path.dirname(host), exist_ok=True)
            if mode is None:
                mode = 0o644
        old = None
        if mode is None:
            old = stat.S_IMODE(os.stat(host).st_mode)
            if not old & 0o200:
                os.chmod(host, old | 0o200)
        with open(host, 'w', encoding='utf-8', errors='surrogateescape') as f:
            f.write(text)
        os.chmod(host, mode if mode is not None else old)

    def require(self, path, why):
        if not self.exists(path):
            raise StigError('%s is missing from the image, needed for %s' % (path, why))

    def _ids(self, path):
        ids = {}
        if self.exists(path):
            for line in self.read(path).splitlines():
                f = line.split(':')
                if len(f) > 2:
                    ids[f[0]] = int(f[2])
        return ids

    def chown(self, path, user=None, group=None):
        uid = -1 if user is None else self.users[user]
        gid = -1 if group is None else self.groups[group]
        host = self.host(path)
        mode = stat.S_IMODE(os.stat(host).st_mode)
        os.chown(host, uid, gid)
        os.chmod(host, mode)    # chown clears setuid/setgid

    def set_option(self, path, key, value, sep=' = '):
        """Set "key<sep>value", dropping any other active assignment of key."""
        pattern = re.compile(r'^\s*%s(\s*=|\s|$)' % re.escape(key))
        line = key if value is None else key + sep + value
        out, done = [], False
        for old in self.read(path).splitlines():
            if pattern.match(old):
                if not done:
                    out.append(line)
                    done = True
                continue
            out.append(old)
        if not done:
            out.append(line)
        self.write(path, '\n'.join(out) + '\n')

    def find_command(self, name):
        for d in COMMAND_DIRS + LIBEXEC_DIRS:
            if self.exists(d + '/' + name):
                path = self.resolve(d + '/' + name)
                if os.path.basename(path) in MULTICALL:
                    return None
                return path
        return None

    def regular_files(self, dirs):
        """Yield (target path, lstat) for everything below dirs, each once."""
        seen = set()
        for d in dirs:
            top = self.resolve(d)
            if top in seen or not os.path.isdir(self.root + top):
                continue
            seen.add(top)
            yield top, os.lstat(self.root + top)
            for base, subdirs, files in os.walk(self.root + top):
                rel = base[len(self.root):]
                for n in subdirs + files:
                    st = os.lstat(os.path.join(base, n))
                    if not stat.S_ISLNK(st.st_mode):
                        yield os.path.join(rel, n), st

    # -- rules ---------------------------------------------------------------

    def banner(self):
        """V-260525: local and SSH logon banner."""
        text = self.read(TEMPLATES + '/banner')
        for path in ('/etc/issue', '/etc/issue.net'):
            self.write(path, text, 0o644)

    def login_defaults(self):
        """V-260545, V-260546, V-260547, V-260555, V-260572."""
        self.require('/etc/login.defs', 'V-260545')
        for key, value in (('PASS_MIN_DAYS', '1'), ('PASS_MAX_DAYS', '60'),
                           ('UMASK', '077'), ('ENCRYPT_METHOD', 'SHA512')):
            self.set_option('/etc/login.defs', key, value, '\t')
        self.require('/etc/default/useradd', 'V-260547')
        self.set_option('/etc/default/useradd', 'INACTIVE', '35', '=')
        # OE sets "umask 022" in /etc/profile and in the .bashrc that every new user
        # gets. Both would override login.defs.
        paths = ['/etc/profile', '/etc/bashrc', '/etc/bash.bashrc'] + [
            h[len(self.root):] for pattern in (
                '/etc/profile.d/*.sh', '/etc/skel/.*', '/root/.*', '/home/root/.*', '/home/*/.*')
            for h in sorted(glob.glob(self.root + pattern)) if os.path.isfile(h) and not os.path.islink(h)]
        for path in paths:
            if self.exists(path):
                text = self.read(path)
                new = re.sub(r'(?m)^(\s*)umask\s+\d+', r'\1umask 077', text)
                if new != text:
                    self.write(path, new)

    def password_quality(self):
        """V-260560 .. V-260567."""
        path = '/etc/security/pwquality.conf'
        self.require(path, 'V-260560')
        for key, value in (('ucredit', '-1'), ('lcredit', '-1'), ('dcredit', '-1'),
                           ('ocredit', '-1'), ('dictcheck', '1'), ('minlen', '15'),
                           ('difok', '8'), ('enforcing', '1')):
            self.set_option(path, key, value)

    def pam(self):
        """V-260549 .. V-260551, V-260567, V-260569, V-260570, V-260575."""
        path = '/etc/security/faillock.conf'
        self.require(path, 'V-260549')
        for key, value in (('audit', None), ('silent', None), ('deny', '3'),
                           ('fail_interval', '900'), ('unlock_time', '0')):
            self.set_option(path, key, value)

        smartcard = self.config.get('STIG_SMARTCARD') == '1'
        self.write('/etc/pam.d/common-auth', PAM_AUTH.format(
            smartcard='auth	[success=2 default=ignore]	pam_pkcs11.so\n' if smartcard else '',
            smartcard_ids=', V-260575' if smartcard else ''))
        self.write('/etc/pam.d/common-password', PAM_PASSWORD)

        session = self.read('/etc/pam.d/common-session')
        for module, control in (('pam_limits.so', 'required'), ('pam_umask.so', 'optional')):
            if not re.search(r'(?m)^\s*session\s.*%s' % re.escape(module), session):
                session = session.rstrip('\n') + '\nsession\t%s\t%s\n' % (control, module)
        self.write('/etc/pam.d/common-session', session)

        if self.exists('/etc/pam.d/login'):
            login = [l for l in self.read('/etc/pam.d/login').splitlines()
                     if not re.match(r'\s*session\s.*(pam_lastlog|pam_loginuid)\.so', l)]
            # Without pam_loginuid a console session has no audit uid and none of
            # the "auid>=1000" audit rules ever match it.
            self.write('/etc/pam.d/login', '\n'.join(
                ['session    required   pam_lastlog.so showfailed',
                 'session    required   pam_loginuid.so'] + login) + '\n')

        # V-260570: no PAM service may accept an empty password.
        for host in glob.glob(self.host('/etc/pam.d') + '/*'):
            path = '/etc/pam.d/' + os.path.basename(host)
            text = self.read(path)
            new = re.sub(r'(?m)^([^#\n]*?)[ \t]+nullok(_secure)?\b', r'\1', text)
            if new != text:
                self.write(path, new)

        # A missing module in these stacks would lock everybody out.
        needed = set()
        for name in ('common-auth', 'common-password', 'common-session', 'login'):
            if self.exists('/etc/pam.d/' + name):
                for line in self.read('/etc/pam.d/' + name).splitlines():
                    if not line.lstrip().startswith(('#', '-')) and ' optional' not in line and '\toptional' not in line:
                        needed.update(re.findall(r'\bpam_\w+\.so\b', line))
        missing = sorted(m for m in needed if not any(
            self.exists(d + '/security/' + m) for d in LIBRARY_DIRS))
        if missing:
            raise StigError('PAM modules used by the login stack are not installed: %s'
                            % ', '.join(missing))

    def smartcard(self):
        """V-260576 .. V-260579."""
        if self.config.get('STIG_SMARTCARD') != '1':
            return
        path = '/etc/pam_pkcs11/pam_pkcs11.conf'
        self.require(path, 'V-260576')
        text = self.read(path)
        text, policies = re.subn(r'(?m)^(\s*)cert_policy\s*=.*$',
                                 r'\1cert_policy = ca,signature,ocsp_on,crl_auto;', text)
        text, mappers = re.subn(r'(?m)^(\s*)use_mappers\s*=.*$', r'\1use_mappers = pwent;', text)
        if not policies or not mappers:
            raise StigError('%s has no cert_policy or use_mappers line to set' % path)
        self.write(path, text)

    def sshd(self):
        """Make sure 00-stig.conf wins: sshd uses the first value it reads."""
        include = 'Include /etc/ssh/sshd_config.d/*.conf'
        self.require('/etc/ssh/sshd_config.d/00-stig.conf', 'V-260525')
        self.require('/etc/ssh/sshd_config', 'V-260523')
        for path in ('/etc/ssh/sshd_config', '/etc/ssh/sshd_config_readonly'):
            if self.exists(path):
                lines = [l for l in self.read(path).splitlines() if l.strip() != include]
                self.write(path, '\n'.join([include] + lines) + '\n')

    def sudo(self):
        """V-260558: no password-less privilege escalation."""
        files = ['/etc/sudoers'] + sorted(
            '/etc/sudoers.d/' + os.path.basename(h)
            for h in glob.glob(self.host('/etc/sudoers.d') + '/*'))
        for path in files:
            if not self.exists(path):
                continue
            out = []
            for line in self.read(path).splitlines():
                if not line.lstrip().startswith('#'):
                    if '!authenticate' in line:
                        line = '# disabled by meta-stig (V-260558): ' + line
                    elif 'NOPASSWD' in line:
                        self.note('%s: removed NOPASSWD from "%s"' % (path, line.strip()))
                        line = re.sub(r'NOPASSWD\s*:\s*', '', line)
                out.append(line)
            self.write(path, '\n'.join(out) + '\n')

    def chrony(self):
        """V-260519, V-260520."""
        path = next((p for p in ('/etc/chrony.conf', '/etc/chrony/chrony.conf')
                     if self.exists(p)), None)
        if not path:
            raise StigError('chrony.conf is missing from the image, needed for V-260519')
        servers = self.config.get('STIG_NTP_SERVERS', '').split()
        out = []
        for line in self.read(path).splitlines():
            if re.match(r'\s*makestep\b', line):
                continue
            if servers and re.match(r'\s*(server|pool|peer)\s', line):
                line = '#' + line
            out.append(line)
        out += ['', '# meta-stig: V-260519, V-260520']
        out += ['server %s iburst maxpoll 16' % s for s in servers]
        out.append('makestep 1 1')
        self.write(path, '\n'.join(out) + '\n')
        if not servers:
            self.warnings.append('STIG_NTP_SERVERS is empty, V-260519 is an open finding')

    def timezone(self):
        """V-260521."""
        for zone in ('Etc/UTC', 'UTC', 'Universal'):
            if self.exists('/usr/share/zoneinfo/' + zone):
                link = self.root + '/etc/localtime'
                if os.path.lexists(link):
                    os.remove(link)
                os.symlink('/usr/share/zoneinfo/' + zone, link)
                self.write('/etc/timezone', zone + '\n', 0o644)
                return
        # Without time zone data libc and systemd use UTC.

    def rsyslog(self):
        """V-260510: /var/log/syslog belongs to the syslog user."""
        if self.exists('/etc/rsyslog.conf'):
            text = self.read('/etc/rsyslog.conf')
            for key, value in (('FileOwner', 'syslog'), ('FileGroup', 'adm'),
                               ('FileCreateMode', '0640')):
                text = re.sub(r'(?m)^\$%s\s.*$' % key, '$%s %s' % (key, value), text)
            self.write('/etc/rsyslog.conf', text)
        # pkill is not part of every image. Without it rsyslog would go on writing to
        # the rotated files, and new messages would be lost.
        for path in ('/etc/logrotate.d/logrotate.rsyslog', '/etc/logrotate.d/rsyslog'):
            if self.exists(path):
                self.write(path, re.sub(r'\S*pkill -HUP rsyslogd', 'systemctl kill -s HUP rsyslog.service',
                                        self.read(path)))

    def firewall(self):
        """V-260515 .. V-260518: rules in the format ufw itself writes."""
        self.require('/etc/ufw/ufw.conf', 'V-260515')
        self.set_option('/etc/ufw/ufw.conf', 'ENABLED', 'yes', '=')
        self.require('/etc/default/ufw', 'V-260518')
        self.set_option('/etc/default/ufw', 'DEFAULT_INPUT_POLICY', '"DROP"', '=')
        self.set_option('/etc/default/ufw', 'DEFAULT_FORWARD_POLICY', '"DROP"', '=')

        rules = []
        for var, action in (('STIG_FIREWALL_LIMIT', 'limit'), ('STIG_FIREWALL_ALLOW', 'allow')):
            for item in self.config.get(var, '').split():
                m = re.fullmatch(r'(\d{1,5})/(tcp|udp)', item)
                if not m or not 0 < int(m.group(1)) < 65536:
                    raise StigError('%s: "%s" is not of the form <port>/tcp or <port>/udp' % (var, item))
                rules.append((action, m.group(2), m.group(1)))

        for path, chain, anywhere in (('/etc/ufw/user.rules', 'ufw', '0.0.0.0/0'),
                                      ('/etc/ufw/user6.rules', 'ufw6', '::/0')):
            self.require(path, 'V-260518')
            text = self.read(path)
            if text.count('### RULES ###\n') != 1 or ':%s-user-input ' % chain not in text:
                raise StigError('%s has an unknown format' % path)
            text = re.sub(r'\n### tuple ### .*\n(-A %s-user-input .*\n)*' % chain, '', text)
            block = ''
            for action, proto, port in rules:
                match = '-A %s-user-input -p %s --dport %s' % (chain, proto, port)
                block += '\n### tuple ### %s %s %s %s any %s in\n' % (action, proto, port, anywhere, anywhere)
                if action == 'limit':
                    block += match + ' -m conntrack --ctstate NEW -m recent --set\n'
                    block += match + (' -m conntrack --ctstate NEW -m recent --update --seconds 30'
                                      ' --hitcount 6 -j %s-user-limit\n' % chain)
                    block += match + ' -j %s-user-limit-accept\n' % chain
                else:
                    block += match + ' -j ACCEPT\n'
            head, tail = text.split('### RULES ###\n', 1)
            if ':%s-user-limit ' % chain not in head:
                # ufw ships user6.rules without the chains that "limit" jumps to
                head += ':%s-user-limit - [0:0]\n:%s-user-limit-accept - [0:0]\n' % (chain, chain)
                tail = ('-A {0}-user-limit -m limit --limit 3/minute -j LOG --log-prefix "[UFW LIMIT BLOCK] "\n'
                        '-A {0}-user-limit -j REJECT\n'
                        '-A {0}-user-limit-accept -j ACCEPT\n').format(chain) + tail
            self.write(path, head + '### RULES ###\n' + block + tail, 0o640)

    def audit(self):
        """V-260591 .. V-260596, V-260599, V-260601 .. V-260649."""
        conf = '/etc/audit/auditd.conf'
        self.require(conf, 'V-260590')
        action = self.config.get('STIG_AUDIT_DISK_FULL_ACTION', 'HALT').upper()
        if action not in ('HALT', 'SINGLE', 'SYSLOG'):
            raise StigError('STIG_AUDIT_DISK_FULL_ACTION must be HALT, SINGLE or SYSLOG')
        for key, value in (
                ('log_file', '/var/log/audit/audit.log'),
                ('log_group', 'root'),
                ('action_mail_acct', self.config.get('STIG_AUDIT_MAIL') or 'root'),
                ('space_left', '25%'),
                ('space_left_action', 'email'),
                # auditd refuses to start unless this is below space_left, so it
                # has to be relative as well (the default is 50 MB).
                ('admin_space_left', '10%'),
                ('disk_full_action', action)):
            self.set_option(conf, key, value)

        remote = self.config.get('STIG_AUDIT_REMOTE_SERVER')
        if remote:
            self.require('/etc/audit/plugins.d/au-remote.conf', 'V-260592')
            self.set_option('/etc/audit/plugins.d/au-remote.conf', 'active', 'yes')
            self.set_option('/etc/audit/audisp-remote.conf', 'remote_server', remote)

        rules = auditrules.generate(
            self.config['TARGET_ARCH'], self.find_command,
            lambda p: p.startswith('/var/run/') or self.exists(os.path.dirname(p)))
        self.write('/etc/audit/rules.d/stig.rules', rules, 0o640)

        directory = self.host('/etc/audit/rules.d')
        names = sorted(n for n in os.listdir(directory) if n.endswith('.rules'))
        self.write('/etc/audit/audit.rules', auditrules.merge(
            self.read('/etc/audit/rules.d/' + n) for n in names), 0o640)

        for host in [self.host('/etc/audit')] + glob.glob(self.host('/etc/audit') + '/**', recursive=True):
            path = host[len(self.root):]
            self.chown(path, 'root', 'root')
            os.chmod(host, 0o750 if os.path.isdir(host) else 0o640)

    def aide(self):
        """V-260586: check the audit tools where they really are."""
        path = '/etc/aide/aide.conf'
        if self.exists(path):
            tools = [self.find_command(t) for t in AUDIT_TOOLS]
            self.write(path, self.read(path).replace('@AUDIT_TOOLS@', '\n'.join(
                '%s p+i+n+u+g+s+b+acl+xattrs+sha512' % t for t in tools if t)))

    def apt(self):
        """V-260476, V-260477."""
        if self.exists('/etc/apt') and self.find_command('apt-get'):
            self.write('/etc/apt/apt.conf.d/99-stig',
                       'APT::Get::AllowUnauthenticated "false";\n'
                       'Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";\n'
                       'Unattended-Upgrade::Remove-Unused-Dependencies "true";\n', 0o644)

    def sssd(self):
        """V-260581."""
        if self.exists('/etc/sssd'):
            self.write('/etc/sssd/conf.d/50-stig.conf',
                       '[pam]\noffline_credentials_expiration = 1\n', 0o600)

    def getty(self):
        """No login prompt may be skipped, whatever the BSP does for debugging."""
        for d in ('/usr/lib/systemd/system', '/lib/systemd/system', '/etc/systemd/system'):
            base = self.host(d)
            for host in glob.glob(base + '/*getty*.service') + glob.glob(base + '/*getty*.d/*.conf'):
                if os.path.islink(host):
                    continue
                path = host[len(self.root):]
                text = self.read(path)
                new = re.sub(r'(?m)^(\s*ExecStart=.*getty.*?)\s+(?:--autologin[= ]\s*|-a\s+)\S+', r'\1', text)
                if new != text:
                    self.note('%s: removed autologin' % path)
                    self.write(path, new)

    def accounts(self):
        """V-260542, V-260543, V-260545 .. V-260547, V-260571."""
        self.require('/etc/shadow', 'V-260571')
        uids = {}
        for line in self.read('/etc/passwd').splitlines():
            f = line.split(':')
            if len(f) < 7:
                continue
            if f[1] == '':
                raise StigError('account %s has no password in /etc/passwd (V-260571)' % f[0])
            uids.setdefault(f[2], []).append(f[0])
        for uid, names in uids.items():
            if len(names) > 1:
                raise StigError('accounts %s share uid %s (V-260543)' % (', '.join(names), uid))

        out, usable = [], set()
        for line in self.read('/etc/shadow').splitlines():
            f = line.split(':')
            if len(f) == 9:
                if f[1] == '':
                    self.note('account %s had an empty password and is now locked' % f[0])
                    f[1] = '!'
                if f[0] == 'root' and self.config.get('STIG_LOCK_ROOT') == '1':
                    f[1] = '!*'
                if f[1].startswith('$') and f[0] != 'root':
                    usable.add(f[0])
                    if not f[1].startswith('$6$'):
                        self.warnings.append('the password hash of %s is not SHA-512 ($6$), V-260572 is '
                                             'an open finding' % f[0])
                    # The password was chosen at build time. "0" forces a change at
                    # the first logon; a real date would instead expire, and then
                    # disable, the account while the image waits to be flashed.
                    f[2], f[3], f[4], f[6] = '0', '1', '60', '35'
            out.append(':'.join(f))
        self.write('/etc/shadow', '\n'.join(out) + '\n')

        admins = set()
        for line in self.read('/etc/group').splitlines():
            f = line.split(':')
            if len(f) == 4 and f[0] == 'sudo':
                admins = {m for m in f[3].split(',') if m}
        if self.config.get('STIG_LOCK_ROOT') == '1' and not admins & usable:
            self.warnings.append(
                'root is locked and no member of group "sudo" has a password: nobody can administer '
                'this image. Create an account as described in the README (First steps).')

    def permissions(self):
        """V-260485 .. V-260487, V-260492 .. V-260500, V-260505 .. V-260507, V-260512, V-260513."""
        def is_system(st):
            return st.st_uid < 1000 and st.st_gid < 1000

        for path, st in self.regular_files(COMMAND_DIRS):
            self._tighten(path, st, None if is_system(st) and not stat.S_ISDIR(st.st_mode) else 'root')
        for path, st in self.regular_files(LIBRARY_DIRS):
            is_lib = stat.S_ISDIR(st.st_mode) or '.so' in os.path.basename(path)
            if is_lib or st.st_mode & 0o022:
                self._tighten(path, st, 'root' if is_lib else None)

        journalctl = self.find_command('journalctl')
        if journalctl:
            self.chown(journalctl, 'root', 'root')
            os.chmod(self.root + journalctl, 0o740)

        for base, dirs, _ in os.walk(self.root):
            for n in dirs:
                host = os.path.join(base, n)
                st = os.lstat(host)
                if stat.S_ISDIR(st.st_mode) and st.st_mode & 0o002 and not st.st_mode & stat.S_ISVTX:
                    self.note('%s: set sticky bit' % host[len(self.root):])
                    os.chmod(host, stat.S_IMODE(st.st_mode) | stat.S_ISVTX)

    def _tighten(self, path, st, owner):
        host = self.root + path
        mode = stat.S_IMODE(st.st_mode)
        if owner and (st.st_uid or st.st_gid):
            self.note('%s: owner %d:%d changed to root:root' % (path, st.st_uid, st.st_gid))
            os.chown(host, 0, 0)
            os.chmod(host, mode)
        if mode & 0o022:
            self.note('%s: mode %o changed to %o' % (path, mode, mode & ~0o022))
            os.chmod(host, mode & ~0o022)

    def logs(self):
        """V-260488, V-260489, V-260508, V-260509."""
        path = self.resolve('/var/log')
        if not os.path.isdir(self.root + path):
            raise StigError('/var/log is not a directory in the image')
        if path.startswith('/var/volatile'):
            self.warnings.append('/var/log is volatile (VOLATILE_LOG_DIR), audit records are lost at reboot: '
                                 'V-260588 and V-260595 are open findings')
        self.chown(path, 'root', 'syslog')
        os.chmod(self.root + path, 0o755)
        for base, _, files in os.walk(self.root + path):
            for n in files:
                host = os.path.join(base, n)
                if not os.path.islink(host) and not re.search(r'([bw]tmp|lastlog)$', n):
                    os.chmod(host, stat.S_IMODE(os.stat(host).st_mode) & 0o640)

    def journal(self):
        """V-260490, V-260501 .. V-260504: systemd-tmpfiles applies every z and a+
        line, so the lines of systemd cannot be overruled from another file. A file of
        the same name in /etc replaces the whole file, which is also the STIG's fix."""
        source = '/usr/lib/tmpfiles.d/systemd.conf'
        self.require(source, 'V-260490')
        out = ['# Written by meta-stig from %s: V-260490, V-260501 .. V-260504' % source]
        changed = 0
        for line in self.read(source).splitlines():
            m = re.match(r'(\S+\s+/(?:run|var)/log/journal(?:/%m)?\s+)(~?)(\d+)(\s.*)', line)
            if m:
                line = '%s%s2640%s' % (m.group(1), m.group(2), m.group(4))
                changed += 1
            elif re.match(r'a\S*\s+/(run|var)/log/journal', line):
                continue            # the ACL would add access for group adm again
            out.append(line)
        if changed < 3:
            raise StigError('%s has no lines for the journal directories' % source)
        self.write('/etc/tmpfiles.d/systemd.conf', '\n'.join(out) + '\n', 0o644)

    def leftovers(self):
        """V-260481 .. V-260483: network services that must not be there."""
        for name, vid in (('telnetd', 'V-260483'), ('in.telnetd', 'V-260483'), ('rshd', 'V-260482'),
                          ('in.rshd', 'V-260482'), ('rlogind', 'V-260482'), ('in.rlogind', 'V-260482'),
                          ('ntpd', 'V-260481'), ('dropbear', 'V-260524')):
            if any(self.exists(d + '/' + name) for d in COMMAND_DIRS):
                self.warnings.append('the image contains %s, %s is an open finding' % (name, vid))


def harden(root, config, note=lambda msg: None):
    """Harden the rootfs in place and return a list of warnings."""
    fs = Rootfs(root, config, note)
    for step in (fs.banner, fs.login_defaults, fs.password_quality, fs.pam, fs.smartcard,
                 fs.sshd, fs.sudo, fs.chrony, fs.timezone, fs.rsyslog, fs.firewall, fs.audit,
                 fs.aide, fs.apt, fs.sssd, fs.getty, fs.accounts, fs.permissions, fs.logs,
                 fs.journal, fs.leftovers):
        step()
    return fs.warnings
