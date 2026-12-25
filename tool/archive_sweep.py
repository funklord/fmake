#!/usr/bin/env python3
"""Build released programs with a bare fmake, each in a machine with its libraries.

    tool/archive_sweep.py [--jobs N] [--keep DIR] [--configured | --paste | --command CMD] PACKAGE...
    tool/archive_sweep.py swaylock foot fuzzel

What Debian packages is what fmake is for, and most of it wants a library that
is not on the machine fmake is written on. Each package gets a throwaway hull
machine: apt installs what its source says it builds with, unpacks the
source, and fmake builds that with nothing said to it. `debian/' is taken out
first, since it is not the author's, and Debian's patches stay in.

One line comes back for each: built, up to date on the second run, or the
exit status; the whole output is in DIR/PACKAGE.log (--keep, or a directory
that is named at the end). A failure is not a fault until it is read: a
program whose configure step probes the machine is not one fmake builds
bare. --configured runs that step first, as its author says to, and then
fmake. --paste builds bare, writes the `[project]' lines that fmake printed into
fmake.toml, and builds again, five times at most: whether what fmake tells a
reader to write is what makes the program build.

HOW IT STOPS: every machine ends with its script or at LIMIT, hull's own
time limit, and takes what it wrote with it, since its disk is memory. No
more than --jobs run at once, two unless told otherwise. Nothing of the
program's own is run but what fmake runs to build it, and its configure step
with --configured, and nothing here can be reached from there.
"""

import argparse
import concurrent.futures
import os
import re
import secrets
import subprocess
import sys
import tempfile

IMAGE = "host-test/excalibur"      # from debrepo-client's host-test
LIMIT = 1500                       # seconds, install and builds together
TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INSIDE = r"""
exec > /out/log 2>&1
export DEBIAN_FRONTEND=noninteractive ICECC=no
pkg=$(cat /out/package)
grep -hE '^deb ' /etc/apt/sources.list /etc/apt/sources.list.d/*.list 2>/dev/null |
	sed 's/^deb /deb-src /' > /etc/apt/sources.list.d/src.list
sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/*.sources
apt-get update -q > /out/apt.log 2>&1
apt-get install -y -q --no-install-recommends build-essential git pkgconf python3 \
	>> /out/apt.log 2>&1 || exit 41
# The image has elogind where Debian's libraries depend on systemd's, and a
# build against those is what is asked for here.
apt-get remove -y -q libelogind-compat apt-emerge >> /out/apt.log 2>&1
apt-get build-dep -y -q --no-install-recommends "$pkg" >> /out/apt.log 2>&1 || exit 42
useradd --create-home user
cd /home/user && mkdir src && cd src
apt-get source -q "$pkg" >> /out/apt.log 2>&1 || exit 43
cd */ && rm -rf debian .pc && chown -R user: . || exit 44
as_user() { runuser -u user -- env HOME=/home/user ICECC=no "$@"; }
as_user sh -c "$(cat /out/command)"
status=$?
echo "=== status $status"
[ $status = 0 ] || exit 50
as_user sh -c "$(cat /out/command)" > /out/again 2>&1
grep -qE '^\[[0-9]+/[0-9]+\]|^LD |^AR ' /out/again && { echo "=== again"; cat /out/again; exit 51; }
exit 0
"""
CONFIGURED = """
if [ ! -e /tmp/configured ]; then
	if [ -x configure ]; then ./configure
	elif [ -f configure.ac ] || [ -f configure.in ]; then autoreconf -fi && ./configure
	elif [ -f meson.build ]; then meson setup build
	elif [ -f CMakeLists.txt ]; then cmake -B build
	fi > /tmp/configured 2>&1 || {
		tail -5 /tmp/configured; echo "!!! its configure step failed"; exit 9; }
fi
fmake -j4"""
PASTE = """cat > /tmp/paste.py <<'PASTE_END'
import re, subprocess, sys

def items(line):
	out, depth, quote, cur = [], 0, None, ""
	for c in line:
		if quote:
			quote = None if c == quote else quote
		elif c in "'\\"":
			quote = c
		else:
			depth += (c == "[") - (c == "]")
		if c == "," and not depth and not quote:
			out.append(cur.strip())
			cur = ""
		else:
			cur += c
	return out + [cur.strip()]

have = {}
for turn in range(5):
	done = subprocess.run(["fmake", "-j4"], capture_output=True, text=True,
	                      errors="replace", timeout=900)
	text = done.stdout + done.stderr
	print("=== after", turn, "paste(s), status", done.returncode)
	print(text)
	new = False
	for m in re.finditer(r"^ *\\[project\\] ((?:defines|cflags|std|include-dirs|exclude) = .*?)"
	                     r"(?: in fmake\\.toml| supplies| says| passes| keeps|$)", text, re.M):
		for item in items(m[1]):
			key, _, value = item.partition(" = ")
			if value[:1] != "[":
				new |= key not in have
				have.setdefault(key, value)
				continue
			got = have.setdefault(key, [])
			for one in re.findall(r"'[^']*'|\\"(?:\\\\.|[^\\"])*\\"", value):
				name = one[1:-1].partition("=")[0] if key == "defines" else one
				if "..." not in one and name not in [n for n, _ in got]:
					got.append((name, one))
					new = True
	if not done.returncode or not new:
		break
	with open("fmake.toml", "w") as f:
		print("[project]", file=f)
		for key, value in have.items():
			print(key, "=", "[" + ", ".join(o for _, o in value) + "]"
			      if isinstance(value, list) else value, file=f)
	print("=== pasted")
	print(open("fmake.toml").read())
sys.exit(done.returncode)
PASTE_END
[ -e fmake.toml ] && exec fmake -j4
python3 /tmp/paste.py"""
SAID = {0: "built", 41: "no compiler could be installed", 42: "its build dependencies do not install",
        43: "no source", 44: "the source did not unpack", 50: "did not build",
        51: "built, and the second run built something again"}


def quoted(text):
	return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def sweep(package, fmake, command, keep):
	"""Try one package. Returns (package, what came of it)."""
	with tempfile.TemporaryDirectory(prefix="archive-sweep.") as out:
		for name, text in (("inside", INSIDE), ("package", package), ("command", command)):
			with open(os.path.join(out, name), "w") as f:
				f.write(text)
		name = f"archive-sweep-{os.getpid()}-{secrets.token_hex(3)}"
		spec = os.path.join(out, "machine.conf")
		with open(spec, "w") as f:
			f.write(f"""(machine (source {quoted(IMAGE)}) (backend chroot) (mutable overlay)
  (hostname {quoted(name)})
  (volumes (volume (host {quoted(fmake)}) (guest "/usr/local/bin") (mode ro))
           (volume (host {quoted(out)}) (guest "/out")))
  (memory "8G") (processes 4096) (time_limit "{LIMIT}s") (stop_grace "2s")
  (labels (by "archive-sweep") (package {quoted(package)}))
  (command "/bin/bash" "/out/inside"))
""")
		try:
			done = subprocess.run(["hull", "run", "-f", spec], stdin=subprocess.DEVNULL,
			                      capture_output=True, text=True, timeout=LIMIT + 60)
			said = SAID.get(done.returncode) or (
				f"the machine ended {done.returncode}: {(done.stdout + done.stderr)[-300:]}")
		except subprocess.TimeoutExpired:
			said = "the machine did not end by its limit"
		text = ""
		for part in ("log",) + (("apt.log",) if not said.startswith(("built", "did not")) else ()):
			try:
				with open(os.path.join(out, part), encoding="utf-8", errors="replace") as f:
					text += f.read()
			except FileNotFoundError:
				pass
		with open(os.path.join(keep, package + ".log"), "w") as f:
			f.write(text)
		return package, said


def main(argv):
	parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
	parser.add_argument("package", nargs="+")
	parser.add_argument("--jobs", type=int, default=2)
	parser.add_argument("--keep", help="where the logs go")
	parser.add_argument("--command", default="fmake -j4", help="run in the source tree instead")
	parser.add_argument("--configured", action="store_true",
	                    help="run the program's own configure step before fmake")
	parser.add_argument("--paste", action="store_true",
	                    help="write what fmake says to into fmake.toml, and build again")
	args = parser.parse_args(argv)
	if args.paste:
		args.command = PASTE
	if args.configured:
		args.command = CONFIGURED
	for package in args.package:
		if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", package):
			parser.error(f"{package!r} is not a package's name")
	keep = args.keep or tempfile.mkdtemp(prefix="archive-sweep-logs.")
	os.makedirs(keep, exist_ok=True)
	good = 0
	with tempfile.TemporaryDirectory(prefix="archive-sweep-fmake.") as frozen:
		# A copy, so that every machine runs one fmake however long this takes.
		with open(os.path.join(TOP, "fmake"), "rb") as f, \
		     open(os.path.join(frozen, "fmake"), "wb") as g:
			g.write(f.read())
		os.chmod(frozen, 0o755)
		os.chmod(os.path.join(frozen, "fmake"), 0o755)
		with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
			for done in concurrent.futures.as_completed(
				[pool.submit(sweep, p, frozen, args.command, keep) for p in args.package]):
				package, said = done.result()
				good += said == "built"
				print(f"{package}: {said}", flush=True)
	print(f"{good} of {len(args.package)} built; logs in {keep}")
	return 0 if good == len(args.package) else 1


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
