#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise exact Apple API selection blocks with linkable SDK fixtures."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
source = (root / 'meson.build').read_text()
proc = source[source.index('# libproc is a desktop'):source.index('# FreeBSD includes a malloc.h')]
env = source[source.index('# _NSGetEnviron is available'):source.index("if glib_conf.has('HAVE_SYS_STATVFS_H')")]
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    headers = work / 'include'
    (headers / 'sys').mkdir(parents=True)
    (headers / 'sys/proc_info.h').write_text(
        'struct proc_fdinfo { int proc_fd; };\n#define PROC_PIDLISTFDS 1\n'
        '#define PROC_PIDLISTFD_SIZE sizeof(struct proc_fdinfo)\n')
    for name, macos, linkable in (('macos', True, True), ('ios', False, True),
                                  ('macos-missing-symbol', True, False)):
        (headers / 'libproc.h').write_text(
            '#define proc_pidinfo whp_test_pidinfo\n' +
            ('static inline ' if linkable else '') +
            'int proc_pidinfo(int p, int f, unsigned long long a, void *b, int s)' +
            (' { return 0; }\n' if linkable else ';\n'))
        (work / 'meson.build').write_text(
            "project('apple-api-policy', 'c')\ncc = meson.get_compiler('c')\n"
            "glib_conf = configuration_data()\nfunctions = []\n"
            "host_system = 'darwin'\n"
            f"is_macos = {'true' if macos else 'false'}\n" + proc + env +
            "glib_conf.set('HAVE__NSGETENVIRON', '_NSGetEnviron' in functions)\n"
            "configure_file(output: 'policy.h', configuration: glib_conf)\n")
        output = work / name
        subprocess.run(['meson', 'setup', str(output), str(work),
                        '-Dc_args=-I' + str(headers)], check=True, capture_output=True)
        config = (output / 'policy.h').read_text()
        assert ('#define HAVE_PROC_PIDINFO' in config) == (macos and linkable), config
        assert ('#define HAVE__NSGETENVIRON' in config) == macos, config
print('macOS / iOS environment and descriptor API selection: 3 cases passed')
