#!/bin/bash
# Install a package on a test host, use it there, and say so only then.
#
#	tool/host_test.sh acemagic-s1 build/deb/fmake_1.02_all.deb 1.02 &&
#		~/src/debrepo/debrepo add build/deb/fmake_1.02_all.deb
#
# A file, because it has to stop at the first thing that fails. Typed as a
# list of commands, `| tail' hid a failed install and `set -e' did nothing in
# the shell a session's commands run in, and 1.01-014 and 1.01-017 were both
# published before anything had tested them (2026-12-17).
set -euo pipefail
host=$1 deb=$2 version=$3 name=$(basename "$2")
scp -q -o ConnectTimeout=15 "$deb" "$host:/tmp/$name"
ssh -o ConnectTimeout=15 "$host" "bash -s $name $version" <<'R'
set -euo pipefail
cd /tmp
emerge -p "./$1" | grep ebuild || true
apt-get -s install "./$1" | grep ^Inst || true
sudo -n emerge "./$1" > "em.$$" 2>&1 || { tail -5 "em.$$"; exit 1; }
rm -f "em.$$" "$1"
test -z "$(dpkg --audit)"
test "$(fmake --version | head -1)" = "fmake $2"
d=$(mktemp -d); cd "$d"
printf 'int f(void);\nint main(void){return f();}\n' > main.c
echo 'int f(void){return 0;}' > f.c
fmake > out; tail -1 out
fmake > out; grep -q 'up to date' out
fmake --share true
sudo -n fmake --version > /dev/null
test -z "$(find ~/.cache/fmake/pycache -user root 2>/dev/null)"
time fmake --version | sed -n 2p
cd /; rm -r "$d"
R
echo "PASSED on $host: $version"
