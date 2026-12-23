#!/bin/bash
# Install a package in throwaway machines, use it there, and say so only then.
#
#	tool/host_test.sh build/deb/fmake_1.02_all.deb &&
#		~/src/debrepo/debrepo add build/deb/fmake_1.02_all.deb
#
# host-test (debrepo-client) installs it by emerge and by apt, each in a hull
# machine of its own, stops at the first thing that fails and writes the
# record `debrepo add' asks for; what follows `--' is what fmake adds to
# that, run in each machine.
set -euo pipefail
deb=$1
version=$(dpkg-deb -f "$deb" Version)
exec host-test "$deb" -- "version=$version
$(cat <<'R'
# The check runs as root. fmake is used by an account, and root's use of it
# with that account's HOME, as sudo may keep it, must leave no file there
# that the account cannot replace.
useradd --create-home user
# fmake depends on no compiler, and the image has none.
DEBIAN_FRONTEND=noninteractive apt-get install -y -q gcc libc6-dev > /tmp/gcc.log 2>&1 ||
	{ tail -5 /tmp/gcc.log; exit 1; }
cd /home/user
as_user() { runuser -u user -- env HOME=/home/user "$@"; }
test "$(as_user fmake --version | head -1)" = "fmake $version"
as_user mkdir tree; cd tree
printf 'int f(void);\nint main(void){return f();}\n' > main.c
echo 'int f(void){return 0;}' > f.c
as_user fmake > ../out; tail -1 ../out
as_user fmake > ../out; grep -q 'up to date' ../out
as_user fmake --share true
HOME=/home/user fmake --version > /dev/null
test -d /home/user/.cache/fmake/pycache
test -z "$(find /home/user/.cache/fmake/pycache -user root)"
time as_user fmake --version | sed -n 2p
R
)"
