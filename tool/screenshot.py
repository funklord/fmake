#!/usr/bin/env python3
"""Pictures of fmake at work, for the README: `make screenshots`.

Each scene builds a small demo tree -- a program, two library sources it
reaches by symbol, one it does not, and libm by way of sin() -- with the
fmake in this tree, under a pseudo-terminal so it colours its output as it
would for a person, and renders what it printed as SVG: text rather than
pixels, a few kilobytes, readable in a diff, sharp at any zoom, and drawn
by GitHub like any image. The tree is written fresh into a temporary
directory each time, so nothing of the machine's is in the picture.

Regenerate when the output changes visibly, not per build: each file is
replaced, never versioned beside the last. Stdlib only, like the program
it photographs. The renderer follows apt-emerge's tool/screenshot.py.
"""

import html
import os
import pty
import re
import select
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "doc", "screenshot")

DEMO = {
	"src/main.c":
		'#include "greet.h"\n#include <stdio.h>\n\n'
		"int main(void) {\n"
		'\tprintf("%s\\n", greeting("world"));\n'
		'\tprintf("%.3f\\n", wobble(2.0));\n'
		"\treturn 0;\n}\n",
	"lib/greet.h":
		"const char *greeting(const char *who);\n"
		"double wobble(double x);\n",
	"lib/greet.c":
		'#include "greet.h"\n#include <stdio.h>\n\n'
		"const char *greeting(const char *who) {\n"
		"\tstatic char buf[64];\n"
		'\tsnprintf(buf, sizeof buf, "hello, %s", who);\n'
		"\treturn buf;\n}\n",
	"lib/wobble.c":
		'#include <math.h>\n#include "greet.h"\n\n'
		"double wobble(double x) { return sin(x) * cos(x); }\n",
	"lib/unused.c":
		"int unused_helper(void) { return 1; }\n",
}

# name, command line shown, argv, the line the picture stops before (or
# None). --explain goes on to the flags and every compile line, which are
# wide and say nothing the first sections do not.
SCENES = [
	("build", "fmake", [], None),
	("explain", "fmake --explain", ["--explain"], "  flags"),
]

# xterm's 16 colours, as most dark terminal themes draw them
PALETTE = ["#000000", "#cd3131", "#0dbc79", "#e5e510", "#2472c8", "#bc3fbc",
           "#11a8cd", "#e5e5e5", "#666666", "#f14c4c", "#23d18b", "#f5f543",
           "#3b8eea", "#d670d6", "#29b8db", "#ffffff"]
FG, BG, DIM = "#d4d4d4", "#1e1e1e", "#8a8a8a"
FONT, CHAR_W, LINE_H, PAD = 14, 8.43, 18, 16


def run(tree, argv, limit=1 << 20, timeout=300):
	"""Run fmake under a pty in `tree' and return what it wrote. A pty, not
	a pipe, because fmake colours only a terminal -- which is the point.
	Bounded by `limit' bytes and `timeout' seconds; the child is killed at
	either."""
	pid, fd = pty.fork()
	if pid == 0:
		os.chdir(tree)
		os.environ.pop("NO_COLOR", None)
		os.environ["TERM"] = "xterm-256color"
		os.environ["COLUMNS"] = "100"
		os.execvp(sys.executable,
		          [sys.executable, os.path.join(ROOT, "fmake")] + argv)
	out = bytearray()
	deadline = time.monotonic() + timeout
	while len(out) < limit:
		left = deadline - time.monotonic()
		if left <= 0:
			break
		ready, _, _ = select.select([fd], [], [], left)
		if not ready:
			continue
		try:
			chunk = os.read(fd, 65536)
		except OSError:             # EIO: the child closed the terminal
			break
		if not chunk:
			break
		out += chunk
	else:
		os.kill(pid, 9)
	if time.monotonic() >= deadline:
		os.kill(pid, 9)
	os.close(fd)
	_, status = os.waitpid(pid, 0)
	return out.decode("utf-8", "replace"), os.waitstatus_to_exitcode(status)


def spans(line):
	"""Split one line at its SGR sequences: [(text, colour, bold, dim)]."""
	out, fg, bold, dim = [], None, False, False
	for part in re.split(r"(\x1b\[[0-9;]*m)", line):
		m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
		if not m:
			if part:
				out.append((part, fg, bold, dim))
			continue
		for code in [int(c) if c else 0 for c in m[1].split(";")]:
			if code == 0:
				fg, bold, dim = None, False, False
			elif code == 1:
				bold = True
			elif code == 2:
				dim = True
			elif code == 22:
				bold = dim = False
			elif 30 <= code <= 37:
				fg = code - 30
			elif 90 <= code <= 97:
				fg = code - 90 + 8
			elif code == 39:
				fg = None
	return out


def svg(title, lines):
	cols = max(len(re.sub(r"\x1b\[[0-9;]*m", "", l)) for l in lines)
	cols = max(cols, len(title) + 2)
	w = int(cols * CHAR_W + 2 * PAD)
	h = (len(lines) + 1) * LINE_H + 2 * PAD
	body = [f'<text x="{PAD}" y="{PAD + LINE_H - 4}" xml:space="preserve">'
	        f'<tspan fill="{PALETTE[2]}" font-weight="bold">$ </tspan>'
	        f'<tspan fill="{FG}" font-weight="bold">{html.escape(title)}'
	        f'</tspan></text>']
	for i, line in enumerate(lines, 1):
		y = PAD + (i + 1) * LINE_H - 4
		tspans = []
		for text, fg, bold, dim in spans(line):
			if fg is not None:
				colour = PALETTE[fg + (8 if bold and fg < 8 else 0)]
			else:
				colour = DIM if dim else FG
			weight = ' font-weight="bold"' if bold else ""
			tspans.append(f'<tspan fill="{colour}"{weight}>'
			              f'{html.escape(text)}</tspan>')
		body.append(f'<text x="{PAD}" y="{y}" xml:space="preserve">'
		            + "".join(tspans) + "</text>")
	return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" '
	        f'height="{h}" viewBox="0 0 {w} {h}" role="img">\n'
	        f"<title>{html.escape(title)}</title>\n"
	        f'<rect width="100%" height="100%" rx="6" fill="{BG}"/>\n'
	        f'<g font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" '
	        f'font-size="{FONT}">\n' + "\n".join(body) + "\n</g>\n</svg>\n")


def lines_of(text, stop):
	text = re.sub(r"\x1b\[[0-9;]*[A-LN-Za-ln-z]", "", text)   # not SGR
	out = []
	for line in text.replace("\r\n", "\n").rstrip("\n").split("\n"):
		line = line.split("\r")[-1]
		if stop is not None and re.sub(r"\x1b\[[0-9;]*m", "",
		                               line).startswith(stop):
			out.append("  ...")
			break
		out.append(line)
	return out


def main():
	os.makedirs(OUT, exist_ok=True)
	for name, title, argv, stop in SCENES:
		# A fresh tree per scene, so the build scene compiles and the
		# explain scene is not reading a cache the other left. Named
		# `greet', which is what the program is called after.
		with tempfile.TemporaryDirectory(prefix="fmake-shot-") as work:
			tree = os.path.join(work, "greet")
			for rel, body in DEMO.items():
				path = os.path.join(tree, rel)
				os.makedirs(os.path.dirname(path), exist_ok=True)
				with open(path, "w") as fh:
					fh.write(body)
			text, rc = run(tree, argv)
		if rc != 0:
			sys.stderr.write(text)
			sys.exit(f"screenshot {name}: fmake exited {rc}")
		path = os.path.join(OUT, name + ".svg")
		with open(path + ".new", "w", encoding="utf-8") as fh:
			fh.write(svg(title, lines_of(text, stop)))
		os.replace(path + ".new", path)
		print(f"wrote {os.path.relpath(path, ROOT)}")


if __name__ == "__main__":
	main()
