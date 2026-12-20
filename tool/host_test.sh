#!/bin/bash
# Install a package on a test host, use it there, and say so only then.
#
#	tool/host_test.sh acemagic-s1 build/deb/fmake_1.02_all.deb &&
#		~/src/debrepo/debrepo add build/deb/fmake_1.02_all.deb
#
# ~/.claude/tool/host-test installs it, stops at the first thing that fails
# and writes the record `debrepo add' asks for; what follows `--' is what
# fmake adds to that, run on the host.
set -euo pipefail
host=$1 deb=$2
version=$(dpkg-deb -f "$deb" Version)
exec ~/.claude/tool/host-test "$host" "$deb" -- "version=$version
$(cat <<'R'
test "$(fmake --version | head -1)" = "fmake $version"
mkdir tree; cd tree
printf 'int f(void);\nint main(void){return f();}\n' > main.c
echo 'int f(void){return 0;}' > f.c
fmake > out; tail -1 out
fmake > out; grep -q 'up to date' out
fmake --share true
sudo -n fmake --version > /dev/null
test -z "$(find ~/.cache/fmake/pycache -user root 2>/dev/null)"
time fmake --version | sed -n 2p
R
)"
