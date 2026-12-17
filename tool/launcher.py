#!/usr/bin/env python3
"""What `make install' puts at bin/fmake: start ../share/fmake/fmake.py.

Python keeps the compiled form of a module and never of the script it is
given, and compiling fmake takes half a second of every start. So the
installed program is this, and fmake itself is loaded as a module whose
compiled form is kept in the user's own cache (project.md section 689).
Everything else about it is the script's. The script also runs as it is.
"""

import importlib.machinery
import importlib.util
import os
import sys


def load(path):
	"""fmake's module, from the cache where that holds this very file."""
	home = os.path.expanduser("~")
	base = os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache")
	# Under sudo HOME can still be the caller's, and a file root left in
	# their cache is one they could not replace at the next version.
	owner = base if os.path.isdir(base) else home
	try:
		theirs = os.stat(owner).st_uid == os.geteuid()
	except OSError:
		theirs = False
	kept = sys.pycache_prefix, sys.dont_write_bytecode
	# For this one file: left set, Python would look there for the standard
	# library too, and compile all of it again.
	sys.pycache_prefix = os.path.join(base, "fmake", "pycache")
	sys.dont_write_bytecode = not theirs
	try:
		loader = importlib.machinery.SourceFileLoader("fmake", path)
		code = loader.get_code("fmake")
	finally:
		sys.pycache_prefix, sys.dont_write_bytecode = kept
	spec = importlib.util.spec_from_file_location("fmake", path)
	module = importlib.util.module_from_spec(spec)
	sys.modules["fmake"] = module
	exec(code, module.__dict__)
	return module


if __name__ == "__main__":
	top = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
	load(os.path.join(top, "share", "fmake", "fmake.py")).run_as_program()
