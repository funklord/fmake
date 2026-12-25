# fmake

**Source in, program out.**

Building a C or C++ program means first describing the build: which source
files make up which program, which libraries the result has to be linked
against, and in what order. That description lives in a file beside the
code — a `Makefile`, a `CMakeLists.txt`, a `meson.build` — it has to
exist before anything can compile, and it has to be corrected every time a
file is added, renamed or moved. For most programs it states nothing a
careful reader of the source could not have worked out, and keeping it
correct is overhead that falls hardest on the smallest programs: a one-file
tool, a scratch reproduction of a bug, a directory of twenty test drivers
over one library.

fmake works it out instead. Run it in a directory of C, C++, assembly or
Rust and it finds the programs, compiles them and links them, with no build
file of any kind:

```sh
$ ls
main.c
$ fmake
[1/1] CC  main.c
LD  hello
* built hello
```

It reads the source for what each file needs, and the compiled objects'
symbol tables for what satisfies those needs — so the link set is what the
code actually calls rather than what somebody remembered to list. Every
decision it makes, `fmake --explain` prints with the evidence for it, down
to the command line. And when you want it gone, `fmake --eject` writes a
standalone `Makefile` or `build.ninja` with nothing in it referring back to
fmake. It is one Python file, with no dependencies beyond the 3.11 standard
library.

![fmake building a tree with no build file: it compiles src/main.c and the
two library sources it calls, links the program greet with -lm, and says
lib/unused.c was not compiled because nothing reaches
it](doc/screenshot/build.svg)

![fmake --explain on the same tree: the include path it inferred, the link
set with the symbol that pulled in each file, -lm chosen for sincos, and
every external symbol with the file that references
it](doc/screenshot/explain.svg)

---

## What it does that other build systems do not

`make` has you write the rules. Autoconf and Automake have you write
`configure.ac` and `Makefile.am`, and ship a generated `configure` nobody
reads. CMake, Meson and Bazel have you list the sources and name the
libraries — in `CMakeLists.txt`, `meson.build` or `BUILD` — and then run
a generate step. Cargo and `go build` come closest, needing a manifest
rather than rules, but each serves one language and draws its freedom from
a directory layout its ecosystem agreed on in advance. C and C++ never
agreed on one, which is the gap fmake is built for.

- **No build file, rather than a short one.** The common case needs
  nothing: no `fmake.toml`, no init step, no scaffold, no generated file
  left in the tree. `file(GLOB SRC *.c)` in a `CMakeLists.txt` removes the
  source list and leaves you naming every library by hand; fmake removes
  both halves.
- **The link set comes from symbol tables, not from the `#include`
  graph.** `nm` says which object defines a symbol and which one still
  needs it, so one header implemented across three files, a `util.h`
  implemented by `util_posix.c`, and code with no header at all all
  resolve exactly. An undefined `SDL_Init` proves SDL is used, where
  `#include <SDL.h>` only proves a declaration was wanted — so a header
  whose library nothing calls is reported rather than linked. This is what
  the tools that glob a directory get wrong.
- **One compile per translation unit, across every program.** Twenty test
  drivers over one library compile that library once and link twenty
  closures. Twenty `add_executable` calls over the same sources compile it
  twenty times unless somebody remembers to make it a library first.
- **A build fact lives in the source file it is about.** `@libs`, `@cflags`
  and the rest are comments in the file that motivated them, so they
  survive it being moved, copied into another project, or deleted. A
  `CMakeLists.txt` entry for a file that has gone is dead text that
  nothing reports.
- **Every inference is explainable.** The others have little to explain
  because they infer little; fmake infers a great deal, and is held to
  showing its work — which flag won and which directory file set it, where
  an `-I` came from, why a library was linked, and the exact argv.
- **Mixed languages with no build file at all.** A `lib.rs` becomes a
  static library and a `main.c` that calls into it links against it,
  because membership is decided from symbols rather than from
  declarations. Cargo will not build the C; CMake wants a custom command.
- **C++20 modules in the order they have to be built, from no build
  file.** `import` is an edge the `#include` graph cannot see, so the
  compile order is a levelisation nothing in the sources states. CMake
  wants a `FILE_SET CXX_MODULES` and a recent generator; a hand-written
  `Makefile` wants the module dependency order written out and kept
  correct. fmake reads the `import` edges and builds the interfaces
  first.
- **Leaving is a supported operation, not an escape hatch.** `--eject`
  output is byte-stable and meant to be committed and maintained by hand.
  CMake's and Meson's generated build files are disposable intermediates,
  and Autoconf's `configure` is committed but unmaintainable.

The target is desktop applications and tools, and the intent is that they
build with no build file even when they are awkward ones: Qt programs,
where `Q_OBJECT`, `#include "ui_*.h"` and the resource paths you open are
the declarations and moc, uic and rcc follow from them; Wayland programs,
where `#include "xdg-shell-client-protocol.h"` is the declaration and
wayland-scanner follows from it; GTK programs, whose GResources are
embedded for the program that opens them; trees that ship
prebuilt `.a` archives; libraries that have to be installed with a `SONAME`
that still resolves afterwards; C++20 named modules, where the compile
order is a levelisation of the `import` graph and no build file states it.
Those work today.

The one question it cannot reach is *what do I compile*. Symbol inference
answers what to link, and when a library is absent there is no call to
infer from — so a project whose feature detection decides whether code
exists at all has to be told those `-D`s. It is not a package manager and
fetches nothing, and it does not do header units or `import std;`. It
builds for Linux and the Unixes, and from a Linux box for Windows with
mingw and for macOS with an SDK; it runs on Windows itself with Python and
a MinGW, Qt's own included. `cl.exe` is not attempted.

---

## Contents

[What it does that other build systems do not](#what-it-does-that-other-build-systems-do-not) ·
[Installing](#installing) ·
[What it works out on its own](#what-it-works-out-on-its-own) ·
[What it finds, and what you have to say](#what-it-finds-and-what-you-have-to-say) ·
[Three ways to use it](#three-ways-to-use-it) ·
[Two things generated from the parser](#two-things-generated-from-the-parser) ·
[Libraries, programs and tests](#libraries-programs-and-tests) ·
[Saying the things it cannot know](#saying-the-things-it-cannot-know) ·
[C++20 modules](#c20-modules) ·
[Rust](#rust) ·
[Qt](#qt) ·
[situ schemas](#situ-schemas) ·
[Commands](#commands) ·
[The exit](#the-exit) ·
[Why you might keep your Makefile](#why-you-might-keep-your-makefile) ·
[Where it fits](#where-it-fits) ·
[Pitfalls](#pitfalls) ·
[Licence](#licence) ·
[Design notes](#design-notes)

---

## Installing

Copy it into `$PATH` and run it in a directory containing source:

```sh
curl -o ~/.local/bin/fmake https://.../fmake && chmod +x ~/.local/bin/fmake
```

Or install it properly:

```sh
make install                 # to /usr/local, PREFIX= to change it
make deb && sudo apt install ./build/deb/fmake_*_all.deb
```

`apt install` rather than `dpkg -i` on purpose: `dpkg` does not resolve
dependencies, so on a machine without the required `python3` it leaves the
package unpacked-but-unconfigured and you have to know to run
`apt-get -f install`. A local path is all `apt` needs to do the right thing.

`make install` puts a small launcher in `bin` and the script itself in
`share/fmake`, so that Python can keep it compiled and it starts in less than
half the time.

`make deb` builds a native Debian package — `fmake` in `/usr/bin`, a manual
page generated by `fmake --man` so it cannot drift from the options, and
`python3 (>= 3.11)` as its only dependency. Products land in `build/`,
settable with `BUILD_DIR=`; the build refuses to run if `fmake` and
`debian/changelog` disagree about the version.

`make lint` builds the package and then checks it with `lintian`, which
passes clean. It is a separate target because the one that says it checks
should not be the one doing the building.

---

## What it works out on its own

Every translation unit defining `main()` at file scope is a program, named
after the file — or after the containing directory when the file is `main.c`.
Everything else follows from the symbols.

**The link set is not guessed.** Objects are compiled, their symbol tables read
with `nm`, and the link set is the transitive closure from the root's object:
for each undefined symbol, link whatever object defines it, and repeat. That is
the same computation the linker performs when deciding which members to pull
out of an archive, so it is exact rather than heuristic — it copes with one
header implemented across three files, with `util.h` implemented by
`util_posix.c`, and with no header at all.

**Not every file is compiled to find that out.** A closure needs objects,
and compiling a whole tree to link a small program would make the first
build cost what the tree costs rather than what the program does. So
candidates are filtered by name first — the tokens of an undefined symbol
against the names each file defines — and the pool widens as the closure
pulls more in. Measured on Angband, 168 real C sources: the include graph
proposes 122, widening adds 29, 151 are compiled and 150 are linked, so
the waste is **one file**. The shape that sounds pathological for this —
a large tree of loosely-coupled files behind a small binary — is the best
case rather than the worst: 201 sources, two compiled.

The filter reads definitions in `.c` and `.cpp`, so a symbol defined in a
*header* is invisible to it, and a file reached only that way is found
only if something else pulls it in. `--widen-all` compiles the whole tree
before deciding, which costs the first build and settles the question.

**Libraries come from the symbols too.** An undefined `SDL_Init` proves SDL is
called; `#include <SDL.h>` only proves a declaration was wanted. Includes
supply the `-I` flags, symbols decide the `-l` flags, and a header whose
library nothing calls is reported and not linked.

**A file named for a platform is built only on it.** `view_android.cpp`,
`net_win32.c`, `osdep-darwin.c`, `blit_aarch64.c` — the files a build system would have put
inside an `if(ANDROID)` and which carry no self-guard because the build
system was what excluded them. The suffix is read only when it cannot mean
anything else: `_win32` yes, `_win` no, because that could be a window;
`_posix` and `_unix` never, because a family is not a platform. `@os` and
`@arch` override the name in both directions.

**A directory for each system is read the same way**: `linux/`, `darwin/` and
`freebsd/` side by side, with a file of the same name in two of them, are one
choice, and the one for the system built for is used. And where several files
define a name and one is named for that system, that one is linked, which
`--explain` says.

**A directory git is told to ignore holds no source.** A `build/` from
another kit is compilable source to a tool that discovers sources by walking
a tree, and to nobody else: fmake found the fifty moc outputs under hydra's
`build-android-arm64-v8a/`, compiled them against the desktop Qt and stopped
on a version mismatch that tree does not have. Asked of git rather than
guessed from the name, so a project whose sources genuinely live under
`build/` — and therefore commits them — is untouched. Directories only, and
what a generator writes is added back by name whatever the walk decided.
Skipped files are counted and the directory named.

**A submodule this tree vendors is fetched before anything is scanned.** A
submodule is a hole in the tree fmake discovers from: before it is fetched
the directory is empty, so a scan that ran first would be correct about a
tree nobody wants. `fmake` clones it and checks out the commit the gitlink
names — `--init`, never `--remote`, because advancing a submodule is a
change to what the project builds against and belongs in a commit somebody
reviews. It says what it is fetching, since a clone is not a compile, and
it stops rather than building less: an unpacked archive carries
`.gitmodules` and none of the contents, and a build that carried on there
would report the missing pieces as errors in your own sources.
`--no-submodules` declines all of it. **A submodule you moved yourself is
left where it is**: one at a commit your tree never recorded is a new version
being taken up, so it is built as it stands, and fmake says so with the
command that records it and the one that goes back. One at a commit the tree
recorded before is out of date, and is updated. A directory that already has the
files, and no checkout of its own, is built as it is.

**A submodule of a submodule is fetched one level at a time**, so a
nested copy of something your tree already vendors is never cloned.

**A project vendored twice is built once, from the copy your tree
chose.** When your tree vendors `qtty` and `fuzznet`, and `fuzznet`
vendors its own `qtty`, both copies are in the tree and every symbol in
them is defined twice. The copy nearer the top is the one your own
gitlink pins, so the nested one is left out and fmake names it. Two
addresses that spell one repository differently (https or SSH, with or
without `.git`, relative to the parent) count as one. Excluding the top
copy chooses the nested one.

**Each project in the tree gets its own copy of a header.** When your
`src/` and a vendored project both include `"miniaudio/miniaudio.h"` and
each vendors one, your files get yours and the vendored project's files
get its own, the way each project's own build would have it.

**C, C++, assembly and Rust.** The first three are one file per object, and
they mix in a single link set because the closure reads symbol tables rather
than source. Rust is not one file per object: a crate root — `main.rs` or
`lib.rs` — plus the files it draws in with `mod` is one unit, and a member is
never compiled on its own. See [Rust](#rust) below.

Run `fmake --explain` to see every decision, down to the exact command line
— including which kind each target is and what decided it.

**To see only the commands, `fmake -n` prints them and builds nothing.**
That is the short answer to "what flags is this compiling with", and it is
worth saying here rather than leaving to the flag table: two projects
reached for `--eject make-fragment` to answer it, which compiles the whole
tree to produce a file they then grepped. `--explain` carries the same
lines beside everything else it knows; `-n` is the one that fits on a
screen.

---

## What it finds, and what you have to say

Every row is a fact a build needs. The middle column is how often fmake
arrives at it without being told; the last is where you say it when it
cannot.

**Always** means it is read off the tree and there is no directive for it.
**Almost always** means a directive exists for the exception rather than
for the rule. **Sometimes** means the common case is found and a
recognisable minority is not. **Never** means fmake cannot know: the fact
is not in the sources.

| Fact | Found on its own | Said where |
|---|---|---|
| Which files are programs | **Always** — a file defining `main()` at file scope | `@kind`, `[target.*] root` |
| What each program links | **Always** — the symbol closure from its object, the computation a linker does over an archive | — |
| Which libraries to link | **Almost always** — an undefined symbol found in an installed library | `@libs` for one with no `.pc`; `@sources` for a plugin no symbol reaches |
| Which `-I` flags | **Almost always** — the package a system header belongs to, via pkg-config | `[project] include-dirs` for a header in a sibling checkout |
| Which of the tree's headers an include means | **Almost always** — the file at the path it names; a file sharing only its name is used and reported as a guess | `[project] external-includes` refuses one that is not the tree's |
| Rebuild after a header changes | **Always** — `-MD` depfiles, read back | — |
| Which files are another platform's | **Almost always** — `_win32`, `_android`, `_aarch64` suffixes | `@os`, `@arch` |
| Directories holding no source | **Always** — asked of git, not guessed from the name | `[project] exclude` where git is not told |
| What an exclude removes | **Both** — the sources under it and the include directories inferred from it | `[project] include-dirs` names one back |
| Qt: what to moc, uic, rcc, lrelease | **Always** — `Q_OBJECT` in the text, `.ui` and `.qrc` by extension, a `.qm` a `.qrc` embeds from the `.ts` beside it | `[toolchain] moc` to name a different one |
| Rust: what a crate contains | **Always** — the root plus what `mod` draws in | `[target.*] name` where the directory name is wrong |
| Protocol Buffers: `.pb.h` and `.pb.cc` | **Almost always** — `x.pb.h` names `x.proto` in the tree, and protoc writes both | `[generate.*]` where the header has another name |
| Wayland: protocol headers and their code | **Almost always** — `NAME-client-protocol.h` names `NAME.xml`, in the tree or installed, and wayland-scanner writes it | `[generate.*]` where the header has another name |
| Qt D-Bus: `xadaptor.h`, `xinterface.h` | **Almost always** — an include of one, and the XML whose name ends in that part; the class it calls is read from the tree's `qt_add_dbus_adaptor` | `[generate.*]` with `qdbusxml2cpp` |
| GLib: a `.gresource.xml`, and `x-marshal.h` from `x-marshal.list` | **Almost always** — a program opens a path the XML declares, or includes the header, and glib-compile-resources or glib-genmarshal writes it | `[generate.*]` for gdbus-codegen, or where the header has another name |
| bison and flex: a parser and its lexer | **Almost always** — a source includes `y.tab.h` or `parse.h`, or calls `yyparse`, and one grammar in the tree is what gives it; output the tree ships is used instead | `[generate.*]` where two grammars could, or the grammar names its own output |
| `config.h` from `config.def.h` | **Always** — where a source includes it and there is none yet | a `config.h` of your own |
| situ: which schemas to compile | **Always** — a source includes the header a schema would write | `[situ] flags` for the rung |
| Vendored submodules | **Always** — `.gitmodules`, fetched before the tree is read | `--no-submodules` declines it |
| A project vendored twice | **Always** — the nested copy of a repository a shallower submodule already is, left out and named | `[project] exclude` the top copy to build the nested one |
| A program's name | **Almost always** — the file; for `main.c`, or a file named like its directory, the project and the directory, so `gui/main.c` and `gui/gui.c` are `<project>-gui` and never a bare `gui`; where two programs' files share a name, their directories, or the directory and the file where one directory holds several, which it reports as a guess | `@target`, `[target.*] name` |
| A library or shared object | **Never** — nothing in a source says "this is a library" | `@kind static\|shared\|library\|module` |
| Which programs are tests | **Sometimes** — a test directory or a `test_` name; `tests/live/` is the `live` group | `@test`, `@test no` |
| Translations and settings schemas an install carries | **Almost always** — the domain a source gives `bindtextdomain`, and `po/` with its `LINGUAS`; the schema whose id a source names | `[project] exclude`, or `@data` |
| Which programs ship | **Sometimes** — every program does, a module never does, and a program under `example/` does not | `@install no`, `@install yes`, `[target.*] install` |
| A file standing in for libc | **Reported, never guessed** — yours is linked and said, a vendored one is refused, and one beside another program's `main()` is that program's alone | `@interpose`, `@kind module`, `[project] exclude` |
| Other generated sources | **Never** — a generator is a command nobody can infer | `[generate.*]`, `@rule`, `fmake.mk` |
| A macro the build injects | **Never** — `-DVERSION=...` is not in the sources; where a CMake, qmake, meson, autoconf or make file of the tree passes it, the error quotes that line, and a macro that such a file passes and the build does without is reported | `[project] defines`, `$file(VERSION)` |
| Public headers to install | **Never** — which headers are API is a decision | `@headers` |
| A published version and `.pc` | **Never** — a version is chosen, not discovered | `@version`, `[target.*] version` |
| A cross toolchain | **Never** — the compiler is a choice about the target | `[toolchain]`, `$CC` |
| Language standard and flags | **Never for the choice** — the defaults are fmake's, not yours; a flag of the tree's own Makefile, CMakeLists.txt, meson.build or qmake file that can change what the program does, `-ffp-contract=off` or `-fwrapv`, is reported with the line to paste | `@std`, `[project] cflags` |

Two things worth reading off that table rather than the prose. The
**Never** rows are all facts that are *decisions* — what to publish, what
to target, what a version is — or commands that exist outside the tree;
none of them is something a cleverer tool would find. And every **Always**
row is a computation over what is already there, which is why it cannot
drift: nothing is written down twice.

---

## Three ways to use it

### Build in the tree

`fmake` in a directory with source in it. Objects and cache go under
`.fmake/`, binaries next to the source, and `fmake --explain` says why.

### Eject the build and commit it

`fmake --eject > Makefile` writes a standalone Makefile — `--eject ninja`
a `build.ninja` — containing everything fmake worked out, with nothing
referring back to fmake. **Your users then need `make` and nothing else.**

That is a smaller thing to agree to than adopting a build tool, and for many
projects it is the whole of what they want: run fmake when the file list
changes, commit the result, and the generated file is the build system.

`--eject make-fragment` goes further in the other direction, writing rules
for an existing Makefile to `include` — so a project keeps whatever its own
build does, and stops maintaining object rules:

```make
.PHONY: all
all: myapp package          # your default goal, kept

include compile.mk          # fmake --eject make-fragment > compile.mk
```

**What comes out is a Makefile that gets the hard parts right.** Every object
is compiled with `-MD -MP -MF` and every depfile is `-include`d back, so a
changed header rebuilds exactly what includes it — including test objects,
which is the omission that produces a struct with one layout in a library
and another in the binary linked against it. There are no pattern rules, so
nothing is an intermediate and `.SECONDARY` has nothing to do. `clean`
removes files it names, one by one, rather than `rm -rf` on a variable
somebody may override.

The output is byte-stable, so committing it produces no diff until the build
genuinely changes, and it links the same binary fmake does — checked on a Qt
browser at 17,845 defined symbols, none differing.

**Diff the flags first.** Ejecting over an existing build system adopts
fmake's defaults in place of whatever that one passed — a language standard,
a warning set. Neither is an error and neither shows up anywhere but the
diff.

**Check the status if a script does the ejecting.** An eject that left
something out still writes the file — the part that worked is worth having
and worth reading — and says so on stderr and in a non-zero exit. That
covers a file that would not compile, and a file that looks like a program
whose object turns out not to export `main()`. Both produce a build file
that looks complete and is not, which is a different hazard from a build
that drops a target: no binary appears, so the next command notices. A
generator that reads the status gets told; one that reads only the output
commits an artifact missing a program, and goes on doing it — the answer is
remembered, so later ejects omit the same program without repeating the
warning.

### Run a C or C++ file as a script

**`fmake --run FILE [ARGS...]` builds a C or C++ file and becomes it**, so a
program can be a script:

```c
#!/usr/bin/env -S fmake --run
#include <stdio.h>
int main(int argc, char **argv) { printf("%d args\n", argc - 1); return 0; }
```

```sh
$ chmod +x hello.c && ./hello.c one two
2 args
```

`env -S` is needed because Linux passes everything after the interpreter as
a single argument. A `#!` line is not valid C — gcc calls it an invalid
preprocessing directive and no compiler here has a flag to overlook one — so
fmake compiles a copy with that line replaced by `#line`. A compiler error
still names your file and your line number.

The shebang is the whole mechanism, deliberately. Registering `.c` with
`binfmt_misc` would make every C file in every project executable, and
almost none of them are programs; the shebang marks the few that are, which
is what a shebang is for.

The build goes under `.fmake/`, so nothing appears beside the script and the
second run is a cache hit rather than a rebuild. Everything after the file
belongs to the program, its exit status is the command's, and its stdin and
terminal are its own — fmake `exec`s rather than waits. A script that needs
more than one file just has them: the closure reaches whatever it calls. A
script in a directory nobody may write to builds in a cache of its own
instead, since that is the one place a scripting front end has to work.

---

## Two things generated from the parser

**`fmake --man` writes the manual page**, so the packaged manual cannot
drift from the options argparse accepts. `make deb` generates it that way.
A project that hand-writes its man page finds out it has drifted when
somebody reads it; generating it means the question never arises, and every
packaged CLI has this problem.

**`fmake --completion bash` writes a shell completion**, for the same
reason and with a sharper edge: a stale completion offers a flag the program
no longer accepts and omits the one you wanted, and neither is an error. It
is wrong in the one place a user trusts without checking. The package
installs one; from a checkout:

```sh
source <(fmake --completion bash)
```

---

## Libraries, programs and tests

**A library and the things that link it is one comment.** The shape most
worth a build system — library sources, one or more programs, tests linking
the library — needs no build file either. With nothing said, the library
sources link straight into whichever program reaches them, which is right
for that binary and produces no archive:

```
$ fmake
[1/2] CC  ncfg_client.c
[2/2] CC  tests/client_test.c
LD  client_test
```

`@kind static` in the source that heads the library says the archive is a
deliverable in its own right. The link set is still computed from symbols,
so the archive gets the units the library needs and the test binary is
unaffected:

```
$ fmake                       # ncfg_client.c now carries @kind static
AR  libncfg_client.a          #   members: ncfg_client.c.o, ncfg_json.c.o
LD  client_test
```

`@kind shared` builds a `.so` instead, with a soname; `--install` then uses
`@headers` to know what to put in `include/`. `@kind library` builds both —
the archive and the `.so`, from one set of sources, which is how a
distribution ships a library — with one `.pc` and one soname chain; the
archive is `lib<name>.a` and appears as the target `<name>_static`.

`@version_script PATH` (or `[target.NAME] version-script`) links a shared
library against a version script — the list of symbols it exports, with
everything else made local — so an internal helper, or an `LD_PRELOAD`
simulator that carries no project prefix, does not leak out of the `.so`
that consumers link. The map is a link prerequisite, so widening or
narrowing the exported set relinks the library; fmake refuses it on a
program or a static archive, which have no such table to control.

`@kind module` builds a *loadable* shared object — a plugin opened with
`dlopen`, or an `LD_PRELOAD` shim — named by exactly what loads it, with no
`lib` prefix and no `.pc`, since nothing links it by name. It records no
soname either, unless it declares a `version` — which is how a module a
*loader* opens by name, such as an NSS or PAM module, says the name it is
asked for. fmake builds it but does not install it: a Qt plugin, a preload
shim and a `dlopen` plugin each belong somewhere different, so where it
loads from is the project's to say. ossacli's `ossa-sgshim.so` is the shape
of one, and also the case this cannot express yet: a module whose own
sources need a symbol from the library beside it has no way to say so, and
links with it
undefined. fmake says so at the link — naming the symbol, the file in
this tree that defines it, and whether naming that file in `sources`
would take it out of another target — and cannot resolve it for you. A module's sources are its own — a shim that defines `close()` is not pulled into a program
that calls the real one, the way nothing links a module.

**Tests are not built by the default build.** A `main()` under `test/` or
`tests/`, or in a file called `foo_test.c` or `test_foo.c`, roots a test
program — and a plain `fmake` builds the library and the programs without
it. `fmake test` builds and runs them, reporting a failed assertion and a
crash as the different things they are:

```
$ fmake
* 1 test program not built by default (client_test); `fmake test` builds and runs them
[1/3] CC  main.c
LD  myapp

$ fmake test
[1/1] CC  tests/client_test.c
LD  client_test
RUN client_test
* 1 test passed
```

A double under a test directory that stands in for a library function —
one defining `close()`, say, or another name the C library provides — is
kept out of every non-test program: fmake links the real library there,
and the double only where a test pulls it in. So an `LD_PRELOAD` shim or
test double kept in `tests/` cannot end up in a shipped binary the way one
loose in the tree can (see Pitfalls), and no manual exclude list is needed.
A test helper that defines the project's *own* symbols is an ordinary
dependency, built and linked wherever it is used.

`@test live` puts a test in a group of its own, which `fmake test` does not
run and `fmake live` does — for the tests that differ in what they *need*
rather than in what they check, like the ones wanting a network. A `live/`
directory under a test directory says the same thing for everything in it,
so `tests/live/fetch_test.c` is in the `live` group without the annotation;
no other directory name is a group, and a file's own `@test` still wins.
Ejected build files get a rule per group, and `all` depends on none of them.

A test that does not compile, for want of a library say, does not hold back
the others: they run, it is counted as *not run*, and the status is not zero.

`fmake test NAME...` runs only the tests named, which is what re-running one
out of sixty-six wants. Each test gets sixty seconds, because one that hangs
should not suspend the suite — `test-timeout` under `[project]` or `[target.NAME]` changes it, and
`0` removes the limit. A test that times out is reported as having timed
out, which is a different finding from one that returned non-zero and from
one that crashed. The deadline reaches whatever the test started, not just
the process fmake launched.

That buys a fast default build, and it is paid for by the object cache above
being keyed on the configuration — otherwise "build only what you asked for"
is how a stale binary gets tested. `@test` and `@test no` in the source, or
`test = true` / `false` under `[target.NAME]`, override the guess;
`test-args` under `[target.NAME]` gives a test its arguments, after any
under `[project]` that every test takes — raidcfgd hands each suite its
fixture directory that way; `test-cwd`
under either names the directory, inside the tree, it runs from — for a
suite written to run from `test/`, opening `fixture/<name>` — and the
ejected builds `cd` there for the run; `test-env`
under either takes `KEY=VALUE` settings for the environment it runs in --
added to what fmake inherited rather than replacing it, with the target's
setting winning over the project's. Because it adds, **an inherited
variable can be blanked but not unset**: `KEY=` is accepted and arrives
set and empty, which is what a reader wanting it gone has to write.
`QT_QPA_PLATFORMTHEME=` is the case that earns the sentence — a Qt test
run with `QT_QPA_PLATFORM=offscreen` still opens a display if a theme
plugin is named, and the plugin is named by the desktop rather than by
the tree. A value may say `$bin(NAME)` for where
this build puts a target, which is how a test is told the path of the program
it exercises without the filename being written twice; **naming a target that
way also asks for it**, so `fmake test` on a clean tree builds it. Ejected
build files get a `test` target that `all` does not depend on, carry all of
this, and depend on whatever `$bin()` named.

A suite's environment is often load-bearing rather than decorative: beerssh
needs `QT_QPA_PLATFORM=offscreen` or a widget test waits forever on an event
loop, and `QTEST_DISABLE_STACK_DUMP=1 QTEST_DISABLE_CORE_DUMP=1` or a failing
QTest attaches gdb to itself and leaves it there.

**Objects are keyed by the whole configuration**, not just by timestamps:
the compiler, its version, the target platform, and every flag — including
`--cflags` and `[project] cflags`. Changing a flag is not changing a source
file, and nothing in a file tree records that it happened, so a builder that
keys on mtimes alone will happily link objects built with a sanitizer into a
binary without one. Each configuration gets its own object directory, so
switching between them costs a rebuild and never a wrong binary.

---

## Saying the things it cannot know

Three places, divided by what a fact *is* rather than by syntax.

### In the source file — facts about that file

Doxygen-format comments, so the same comment documents and builds. Only
Doxygen's own markers count (`//!`, `///`, `/*!`, `/**`), and unknown commands
like `@brief` are ignored.

```c
/*! @file
 *  @target  myapp
 *  @pkg     sdl2 >= 2.0.18
 *  @libs    m
 *  @std     c17
 */
```

| Directive | Means |
|---|---|
| `@target NAME` | Name of the artifact this file roots — a name, not a path; `-o` moves output |
| `@kind exe\|shared\|static\|library\|module` | Build an archive or `.so` from this file's closure, or both with `library`; `module` is a plainly-named loadable object (a plugin or `LD_PRELOAD` shim); `exe` is inferred from `main()` |
| `@pkg NAME [OP VER]` | pkg-config dependency, version constraint optional |
| `@pkg_optional NAME defines MACRO` | Define `MACRO` for the whole tree if pkg-config finds `NAME`; this file gets `NAME`'s cflags |
| `@libs NAME…` | Raw `-l`, for libraries with no `.pc` file |
| `@cflags …` | Compile flags for this file |
| `@ldflags …` | Link flags, propagated to anything containing this file |
| `@define NAME[=VAL]` | Convenience for `-D` |
| `@std c17\|c++20\|…` | Language standard |
| `@test [GROUP]` / `@test no` | This program is (or is not) a test; `GROUP` puts it in a group `fmake test` skips |
| `@install no` / `@install yes` | Build this and do not ship it — an example kept compiling, a probe beside the tools; `--install`, the ejected install rule and every package format pass it by. A program under `example/` is not shipped by default, and `yes` is how that one is |
| `@os NAME…` / `@arch NAME…` | Build this file only on matching platforms; overrides a `_platform` suffix |
| `@os any` / `@arch any` | The name makes no claim: keep this file on every platform, which a `_platform` suffix or prefix would otherwise deny. Naming `any` beside a platform is refused — it says two things |
| `@interpose` | This file stands in for a libc function on purpose. Without it, a file of your own that does is reported and linked, and one in a vendored checkout is refused — nobody in your tree wrote that, and an interposer there is meant to be preloaded |
| `@sources GLOB…` | Force files into the link that no symbol reaches |
| `@headers PATH…` | A library's public headers, for `--install` |
| `@man PATH…` | Manual pages, installed under `man<N>` by their suffix |
| `@aliases NAME…` | Other names this program installs under, as links beside it — a program that reads `argv[0]` gets a second command rather than a flag |
| `@desktop PATH…` / `@icons PATH…` / `@metainfo PATH…` | A program's desktop entry, icons (SVG, or a square PNG sized from its own header) and AppStream metainfo, installed where a desktop looks; a `.desktop.in` or `.metainfo.xml.in` is filled in from `po/` first |
| `@dbus PATH…` / `@udev PATH…` / `@polkit PATH…` | A system-bus policy (`.conf`, to `share/dbus-1/system.d`), udev rules (`.rules`, to `lib/udev/rules.d`) and a PolicyKit action (`.policy`, to `share/polkit-1/actions`), installed where those daemons read |
| `@data PATH…` | Data files (globs, `**` and all) installed under `share/<program>/`, each keeping its path relative to the tree; name files, not a directory |
| `@completion PATH` | A bash completion, installed to `share/bash-completion/completions/` under the command name (not the file's) — one per program |
| `@version X.Y.Z` | Publishable: writes a `.pc`, and versions a `.so` with its soname chain |
| `@version_script PATH` | A shared library's exported-symbol map (`ld --version-script`); a link prerequisite, so a changed export set relinks; refused off a shared library |
| `@rule …` | A build rule, in Makefile syntax (below) |

`fmake --doxygen-aliases` emits an `ALIASES` block so Doxygen renders these
instead of warning about them.

**`fmake --features` prints what this copy understands** — every directive
name, the directive values that are checked rather than free text, and every
`fmake.toml` key, one per line, derived from the same tables the parser
reads. It exists so a tree can ask instead of building a fixture:
`fmake --features | grep -qx 'directive os=any'` answers whether the fmake on
this machine has that value, and on one too old to have the flag at all the
grep finds nothing and says no by a different route.

**An older fmake is silent about a directive *name* it does not know, and
refuses a *value* it does not know.** Measured against the packaged fmake of
2026-09-04, which predates `@install` and `@kind module`: `@install no` is
read as ordinary comment text and the program is installed anyway, while
`@kind module` stops the build with *kind 'module' is not one of exe, shared,
static*. A config key behaves like the second — `[target.demo] install =
false` stops it with *unknown key 'install'* and lists the keys that version
has. So where a tree has to build with whatever fmake a machine happens to
carry, a new directive name is the one spelling that can quietly do nothing,
and the config file is the one that cannot.

### `fmake.mk` — rules, and flags for the whole project

Makefile syntax, deliberately a small subset: explicit rules, pattern rules,
`.PHONY`, and `$@ $< $^ $*`. No variables, no functions, no conditionals — so
it cannot grow into a program. Recipes are shell.

```make
@std    c17
@libs   m

gen/%.c: proto/%.msg
	python3 tool/gen.py $< $@

.PHONY: flash
flash: firmware
	avrdude -c usbasp -p m328p -U flash:w:$<
```

`fmake flash` builds the prerequisites and runs the recipe. A directive here
applies to the whole project; ones that describe a single file or artifact
(`@target`, `@kind`, `@os`, `@arch`, `@sources`, `@headers`) belong in the
source file or in `fmake.toml`.

The same rule can live in a source comment instead, which is what `@rule` is
for — it goes through the same parser:

```c
/*! @rule gen/table.c: data/table.txt
 *        python3 tool/mktable.py $< $@
 */
```

### `fmake.toml` — the structured things

For facts that belong to no single file and need tables.

```toml
include = ["hal9001.toml"]      # read first, this file on top: tables
                                # merge, lists add, a value here wins --
                                # for a stanza a generator writes

[project]
cflags  = ["-Wall"]
exclude = ["vendor/**"]         # sources AND the include paths under them;
                                # include-dirs below names one back
external-includes = ["android/log.h"]  # never answered by the tree, even
                                # by a file that shares its name

[profile.debug]
cflags  = ["-Og", "-pg"] # -Os is the default; DEBUG=1 gives -Og -g

[target.alpha]                  # two libraries from one overlapping tree
kind    = "static"
sources = ["src/alpha.c", "src/shared.c"]

[target.demo]                   # built so it cannot rot, never shipped
install = false                 # `test = false` is a different question
                                # under example/ this is already the default

[target.screen-probe]           # built only when named: `fmake screen-probe`
default = false                 # a bare run, --install, the ejected `all`
                                # and every package leave it out

[target.client_test]            # `fmake test` runs it with an argument
test-args    = ["doc/schema/socket.json"]
test-timeout = 300              # seconds; 0 removes the limit
test-env     = ["QT_QPA_PLATFORM=offscreen",   # added to, not replacing
                "APP_BINARY=$bin(greet)"]      # where this build put it

[generate.proto]                # a generator, and what it read
command = "protoc --dependency_out=gen/proto.d --c_out=gen $in"
inputs  = ["proto/*.msg"]
outputs = ["gen/msg.c"]
depfile = "gen/proto.d"         # re-runs when anything it opened changes
                                # uses = "mktab" runs a program built from
                                # this tree, and re-runs when it changes

[target.greet]                  # a library other projects can find
kind    = "static"
version = "1.2.3"               # declaring one asks for a greet.pc
headers = ["greet.h"]

[situ]                          # what to pass situc, for a tree of .situ
flags = ["--layer", "converse"] # schemas; which situc is [toolchain]

[target.test_bmp_checked]       # one source, two programs
root    = "test/test_bmp.c"
defines = ["SITU_CHECKED"]      # applied to the root TU, not the closure
                                # without defines, a root names the one
                                # program from that file: a rename

[install]
prefix = "/usr/local"

[package]                       # what a package needs and no file says
maintainer  = "Name <address>"  # required; the version is the VERSION file
homepage    = "https://example.invalid/greet"
section     = "utils"           # Debian's archive section
description = "Greets whoever connects."   # long; a target's own is the synopsis
groups      = ["greeters"]      # system accounts the software needs: a
users       = ["greetd"]        # postinst, pkggroups/pkgusers, acct-*

[debian.greetd]                 # per binary package, in Debian's words
recommends = ["zlib1g"]         # runtime programs have no abstract form
postinst   = "debian-src/postinst"         # carried verbatim; needs #DEBHELPER#
# Every program ships in one package named as the source, and each
# library in lib<name>-dev; `targets = [...]` under a [debian.NAME]
# puts named targets in a package of their own instead. Under the
# SOURCE's name, `build-depends = [...]` adds what a test run needs
# and nothing can derive; the -dev behind every .pc and the package
# behind every tool the build ran are derived by asking dpkg.

[gentoo]                        # one ebuild per tree, in Portage's words
category = "app-misc"
src-uri  = "https://example.invalid/greet/greet-${PV}.tar.gz"  # where a
                                # release lives is nothing a tree can state
[alpine]                        # one APKBUILD per tree, in abuild's words
makedepends = ["zlib-dev"]      # apk's names; derived where apk is installed
depends     = []                # runtime programs; libraries are traced
[service.greetd]                # a daemon: the glue for each init
systemd  = "packaging/greetd.service"  # or a list, for a .timer or .socket
                                #   beside the .service, named for the service
sysvinit = "packaging/greetd.init"    # an LSB script
openrc   = "packaging/greetd.openrc"  # an openrc-run script
procd    = "packaging/greetd.procd"   # OpenWrt's: rc.common + USE_PROCD=1
# `--install` places the one for the init this machine runs; an ejected
# build asks the same question at install time through INIT, and takes
# INIT=none from a package build. enable, start and restart-on-upgrade
# default to true and are read by the packaging emitters.

[toolchain]                     # cross-compiling
cc   = "aarch64-linux-gnu-gcc"
arch = "aarch64"
pkg-config-path = ["/opt/kit/lib/pkgconfig"]  # a .pc set off the default
                                # path: a Qt kit, an /opt prefix, a cross
                                # tree short of a whole sysroot

[build-toolchain]               # tools that must run on *this* machine
cc = "cc"
```

An `fmake.toml` **below the root** is read for one section, `[directory]`,
which carries compile flags for the files in that directory and below:

```toml
[directory]                     # in src/modules/roc_core/fmake.toml
defines = ["ROC_MODULE=roc_core"]
```

It takes `cflags`, `define`, `defines` and `std` — `[project]`'s
compile-flag keys — and applies them between `[project]` and the file's
own annotations, so an `@define` on a file still wins. Levels accumulate
from the outer directory inwards. Every other section of a non-root file
is ignored, which is what keeps a vendored project's own root `fmake.toml`
from reaching the build that vendors it.

**`[directory]` in the root file is for flags your sources need wherever
they are built.** In your own build it applies to every file, as
`[project]` would; when another tree vendors yours it still applies to
your files, where your `[project]` does not:

```toml
[directory]                     # in the library's own root fmake.toml
defines = ["_GNU_SOURCE"]
```

A tree that vendors yours cannot take these back, so they are for what
is true in every build of it. Feature switches a consumer chooses --
`LIB_LOG_ON` in one program and not in another -- belong in that
consumer's `[project] defines`, which reach your files there as well as
its own, and keep its sources and yours compiled against the same
headers.

**`cc` is a program, not a command line.** A toolchain that targets by flag
rather than by name — clang's `--target`, and any unprefixed cross compiler
— puts the flag in `[project] cflags`, which reaches the compile and the
link alike. `cc = "clang --target=..."` is refused, and says so: fmake asks
that compiler separate questions (`-print-search-dirs`, `-print-multiarch`)
whose answers the flag changes, so a name with a flag hidden in it would
answer for the host while compiling for the target.

Declare `arch` whenever the compiler targets by flag. Without it the build
is refused — from fmake's side, a compiler cross-compiling by flag looks
exactly like the wrong compiler.

**The compiler says what it builds for.** `CC=x86_64-w64-mingw32-gcc fmake`
is a Windows build with no file at all: `-dumpmachine` decides the OS, so
`plat_windows.c` is compiled and `plat_linux.c` is not, and the program is
`hello.exe`. `[toolchain] os` outranks it, for a target a triple cannot
describe.

**A Windows program starts on Windows.** It links `-static`, because
nothing a mingw program takes from its toolchain — libstdc++, libgcc,
winpthread — exists there, so `foo.exe` imports only what the OS ships.
A library available only as a DLL keeps the program dynamic, and
`[toolchain] static-runtime = false` is the way out for a tree that wants
one C++ runtime across a DLL boundary. `@kind shared` builds `libfoo.dll`
and its import library `libfoo.dll.a`, installed to bindir and libdir.

An `.rc` beside a program's source is compiled with windres and linked in,
so an icon, a version and a manifest need no file. Where several programs
share a directory, `name.rc` says which it is for. `[toolchain] windres`
names the tool.

**`--arch NAME` on the command line is the same thing without the file.**
The compiler is found rather than derived — `dpkg-architecture` is asked
for the triplet where it exists, then PATH is read for `<arch>-*-gcc` and
`<arch>-*-clang`, which is what a crossdev toolchain is called — and the
binaries land under `build-<arch>/` so two architectures do not overwrite
each other. A `$CC` or `[toolchain] cc` for a different architecture is
refused naming both.

**`fmake test` and `--run` start a cross build with what can start it**:
`wine` for a Windows program and `qemu-<arch>` for a foreign Linux one,
when they are on PATH. `[toolchain] runner` names another command line,
and an empty one means nothing here can.

**Firmware builds the same way.** A bare-metal compiler says so in its
triple -- `avr`, `arm-none-eabi`, `msp430-elf` -- and fmake builds for OS
`none`, so a file marked `@os linux` stays out. The part goes in
`[project] cflags` (`-mmcu=atmega328p`, or clang's `--target` and
`-mcpu`), the linker script in `ldflags`, and the script's `ENTRY` and
`EXTERN` reach the file that defines them, so a reset handler nothing
calls is still linked. A library that picks each architecture's code
with an `#if` and `#include`s it is read as one unit per generic file,
not one per architecture. SDCC builds the 8051 tier: `.rel` objects
and an Intel hex program, from the tree and from either ejected build.
A stanza a configurator writes (hal9001's `genconfig.py --fmake`) is
pulled in with `include`, so the part is stated once.

**macOS** builds from an SDK the compiler already knows about, an
`x86_64-apple-darwin*-clang` from osxcross or a Mac's own `cc`. Libraries
resolve from the SDK's `.tbd` stubs by symbol, and `#include
<CoreFoundation/CoreFoundation.h>` is `-framework CoreFoundation`.

**A Qt application builds for both, from a kit and the host's own Qt.** Qt
publishes its kits as plain archives, and a tree needs no change.
moc, uic and rcc run on the build machine, so a host Qt of the kit's major is
what generates the code, found by itself.

    # Windows: mingw-w64, and Qt's win64_mingw kit
    PKG_CONFIG_PATH=/path/to/kit/lib/pkgconfig fmake --os windows

    # macOS: an SDK, and Qt's clang_64 kit, which holds frameworks and no .pc
    [toolchain]
    lib-dirs = ["/path/to/kit/lib"]

Homebrew's Qt has `.pc` files naming its frameworks, and fmake reads those; no
build against one has been tried yet.

**On Windows itself**, Qt's installer gives a kit, a MinGW and no
pkg-config, and that is enough: with the kit's and MinGW's `bin` on `PATH`,

    set PKG_CONFIG_PATH=C:\Qt\6.8.2\mingw_64\lib\pkgconfig
    python fmake

fmake reads the `.pc` files itself when no pkg-config is installed. A
Makefile from `--eject make` builds, tests and cleans under that MinGW's
`mingw32-make` with no `sh.exe`, cmd.exe running the recipes, and a
`build.ninja` from `--eject ninja` does the same under `ninja.exe`. A
test's deadline is not enforced there, because cmd has nothing to do it
with. On Windows, install with `fmake --install --prefix DIR`, which
needs no shell; an ejected file's `install` says so under cmd.exe.

A kit's `.pc` files say where Qt built it, and fmake reads them from where
they lie. On Windows a program linking QtWidgets or QtGui opens no console,
which `-mconsole` in `@ldflags` restores, and `--run` and `fmake test` give wine
the kit's DLLs and plugins. On macOS `<QApplication>` is found in the
framework that holds it, the `-framework` words come from the symbols, and the
kit goes on the program's rpath. What is built runs against the kit: putting
the DLLs or a `.app` around it, for another machine, is `windeployqt` and
`macdeployqt`.

**A package set off pkg-config's own path is found by naming it.** A Qt
kit, a library under `/opt` or a home prefix, a foreign-architecture
tree that is not a whole sysroot: its `.pc` files are somewhere
pkg-config does not look, so the header does not resolve and neither the
`-I` nor the `-l` is added. `[toolchain] pkg-config-path` lists the
directories, prepended to any `PKG_CONFIG_PATH` the caller set and made
absolute against the tree; a full `[toolchain] sysroot` still replaces
the search path outright, as it always did.

**A header on a `[project] include-dirs` path is resolved, not
proposed.** When a tree puts a directory on the include path itself --
a Qt kit's `include/`, a cross prefix — a `<header>` found there is
treated the way a header in the tree is: no package is asked for it, so
no package's `-I` joins the line. Without this a cross build resolved
`<QApplication>` through the host's pkg-config and put the host Qt's
headers beside the kit's, which does not compile. It is what lets fmake
cross-compile a Qt application for Android from ordinary keys --
`[toolchain] cc`/`cxx` pointing at the NDK, `os = "android"`,
`include-dirs` and `lib-dirs` at the kit, `moc` at the host Qt of the
kit's version — with the kit's `libQt6*_arm64-v8a.so` resolved by
symbol like any other library. The APK itself — `androiddeployqt`,
Gradle, signing — is not fmake's; the cross build of the code is.

**And those flags reach the questions.** `[project] cflags` are on the
command line when fmake asks `-print-multiarch` and `-print-search-dirs`,
so a `--target` or an `-m32` there moves the triplet and the library search
with it. That is what makes putting the flag there an answer rather than a
formality: without it the compile is cross and the search for libraries is
not, which is a build looking for the target's libraries among the host's.

**A `[profile.NAME]` is a set of flags you switch on by name.** `fmake -p
debug` adds what `[profile.debug]` says to what `[project]` said, so a
profile carries the difference rather than a second copy of everything;
`--explain` prints which profile is in force, and `none` when there is
none. The object directory is keyed on the whole configuration, so
switching profiles does not invalidate the other one's objects — the
second build of either is incremental, at the cost of keeping both.

`DEBUG=1` in the environment is not a profile: it replaces `-Os` with
`-Og -g` and is a switch fmake carries itself, so it works in a tree with
no `fmake.toml` at all. A profile is for flags this project chose; `DEBUG`
is for the one thing every project wants and nobody should have to write
down.

**`defines` in a target's own section are that program's flags.**
`[target.greet] defines = ['DATA_DIR="$root/data"']` compiles `greet`'s
root with the define, once; `$root` and `$file()` expand here as they do
under `[project]`. **A section that names a `root` is a second program from
that file**, and `defines` is what makes it a different one — the shape a
test suite needs when half of what it proves is that its assertions compile
out. Without `defines` a `root` section renames the program from that file
instead, which is how one of two same-named `test/foo_test.c` gets its own
name. In both shapes the defines reach the **root translation unit only**;
everything the closure brings in is the same object both programs link,
which is what makes the second program cost one compile rather than a
second build. **`[project] defines` is the other scope and reaches every
file in the build**, root or not — which is the one to use for a version
macro, since the file that falls back to `"unknown"` is as often a helper
as a `main()`. The caveat above is about a target's own section and nothing
else.

**`cflags` in a target's own section reach everything that target links**,
which is the answer where `defines` is the wrong scope — where the flag
changes a layout, or decides which file provides a symbol at all.
`[target.fancy] cflags = ["-DFEATURE=1"]` gives `fancy` its own copy of
every object in its closure, compiled that way, while the programs beside
it keep theirs. The objects are distinct files, so nothing is shared that
should not be:

```
cc -c impl_new.c -o .fmake/obj/<cfg>/impl_new.c.fancy.o ... -DFEATURE=1
cc -c impl_old.c -o .fmake/obj/<cfg>/impl_old.c.o        ...
```

**The link sets may differ, and that is the point rather than a side
effect.** A `-D` can change which symbols a translation unit defines, so a
flagged target is *closed* over its own objects as well as compiled from
them: given `pick()` defined in `impl_new.c` under the flag and in
`impl_old.c` without it, `fancy` links the first and `plain` the second,
and each reports the other as defining nothing it reaches. Deciding
membership from the shared objects and then linking the flagged ones would
answer the question about one build and act on another.

It costs what it says: a target with `cflags` compiles its own closure, so
two such targets over one tree are two compiles of the shared part. Only
targets that ask pay it, and a tree using none of this grows no extra
objects. It is a program's question — a library or module target is
refused rather than quietly building a pool nothing links.

**`defines` never reach a crate, so they are refused there.** `defines` is
`-D`, which rustc does not take, and there is no per-target `rustflags` — a
second program from a crate root could only be a copy of the first under
another name, and the two would collide over the one depfile rustc names
after the crate root. A `root` section without them renames the crate's
program, as for C.

**A `version` also versions a shared library.** `libgreet.so.1.2.3` is
installed, with `libgreet.so.1` and `libgreet.so` pointing at it, and the
`SONAME` becomes the major alone — so a consumer records `libgreet.so.1`
and a later 1.2.4 can replace it underneath.

**A `version` asks for a pkg-config file.** fmake resolves libraries
*through* pkg-config — a header proposes a module, the module's `.pc`
supplies the flags — so a library it installs should be findable the same
way. Declare a `version` (in `fmake.toml` or as `@version`) and a
`NAME.pc` is written beside the artifacts, installed under
`$(LIBDIR)/pkgconfig`, and removed again by `uninstall`. There is no
default version: a `.pc` without one is a file pkg-config refuses.

`depfile` is `-MD` for generators. A `.y` that `%include`s another file, or
a schema that includes a shared one, re-runs only when the file *named in
`inputs`* changes — everything else has to go in `depends` by hand, and a
hand-kept list is one somebody has to keep right. If your generator can
write a Make-style depfile, name it and fmake reads it back: the tool that
did the reading is the only thing that knows what it read. Declaring one
the command never writes is an error, not an empty list. The tool itself
is an input too: a `situc`, `moc`, `uic` or `rcc` rewritten at the same
path, or a `uses` program rebuilt from the tree, re-runs what it wrote.

Unknown keys are an error, with the valid ones named.

---

## C++20 modules

A `.cppm` or `.ixx` is a module interface. It is compiled before anything
that imports it, and nothing in the tree has to say so:

```sh
$ ls
main.cpp  m.cppm
$ fmake
[1/2] CXXM m.cppm
[2/2] CXX main.cpp
LD  demo
* built demo
```

`import` is an edge the `#include` graph cannot see, so the build order is
a levelisation of the import graph and not something a scan of includes can
produce. That is why a hand-written Makefile for a module tree has to state
the order and keep it right as the tree changes.

An ejected build states it as an ordinary dependency, so make and ninja get
the order without knowing anything about modules:

```make
$(BUILD_DIR)/main.cpp.o: main.cpp $(BUILD_DIR)/m.cppm.o
```

```
build $build_dir/main.cpp.o: cxx main.cpp | $build_dir/m.cppm.o
```

gcc and clang both work. The compiler driver recognises neither suffix --
`g++ -c greet.cppm` warns about a linker input and produces nothing -- so
the compile passes `-x c++`.

A library can publish its interface with `@headers m.cppm`, which installs
the interface *source*. That is what the ecosystem does: a BMI is specific
to one compiler and one set of flags, so it is not a thing to ship.

**Header units and `import std;` are not built.** `import "a.hpp";` does
not compile, and a standard library shipped as a module is not found.

---

## Rust

A `lib.rs` becomes a static library the link set can reach, and a `main.rs`
becomes a program. Nothing else is needed — no `Cargo.toml`, no target list.

```sh
$ ls
main.c  lib.rs  helper.rs
$ fmake
[1/2] RS  lib.rs
[2/2] CC  main.c
LD  demo
```

`lib.rs` is compiled to a staticlib, and from there it is an ordinary archive:
`nm` reads it, the closure links it if something needs it, and what it leaves
undefined is resolved the way any archive's is — which is how `-lgcc_s`
arrives for rustc's unwinder without anyone naming it. **A C program calling
Rust therefore builds from a tree with no build file at all**, which is the
case fmake is unusually placed to do, because it decides link membership from
symbols rather than from declarations.

A **crate is one unit, not one per file.** `mod name;` draws a file in, and so
does `#[path = "..."] mod name;`; those files are inputs to one `rustc` call
and are never compiled separately, because a module handed to rustc on its own
is a crate with no `main()`. A `.rs` that no root reaches is reported the way
an unreferenced C source is — including the ones Cargo would build as programs
of their own, in `examples/`, `benches/` and `tests/`, since what makes those
roots is a rule in the `Cargo.toml` rather than anything in the file. Where
the shape matches, the report says so rather than leaving "nothing declares it
with `mod`" to read as an accusation: Cargo's rule is named as Cargo's, and
`cargo build` is what builds those.

A **crate is named for its directory**, not for the file it is rooted in.
`lib.rs` names nothing — Cargo requires a library crate to be rooted there, so
every crate has one — so `crates/parser/src/lib.rs` builds `libparser.a` and
`crates/parser/src/main.rs` builds `parser`. That is the same name Cargo uses:
in a twenty-one crate workspace the enclosing directory was the `[package]
name` in every one. `@target` and `[target.*] name` override it where a
project disagrees with its own layout.

A **Rust program is linked by rustc**, not by fmake. That is measured rather
than deferential: rustc ships `std` as `.rlib` files with no shared object, so
there is no library for fmake to name, and which rlibs a crate needs lives in
crate metadata rather than in a symbol table. `--explain` says so instead of
printing an empty closure.

**Staleness comes from rustc.** `--emit=dep-info` writes an ordinary Make
depfile naming the whole module graph, so a crate rebuilds on a member the
`mod` scan never saw — an `include!("extra.rs")`, for instance. Both ejected
backends read it too.

`[toolchain] rustc` and `[toolchain] rust-edition` name the compiler and the
edition (default 2021, because rustc's own default of 2015 is wrong for almost
anything written since). `$RUSTFLAGS` and `[project] rustflags` are the flag
band; the C ones are not passed, since rustc would refuse the first `-Os` it
saw. Per-file `@define`, `@std` and `@pkg` are C flags for the same reason and
do not apply to a crate; `@ldflags` does.

**What is not done, deliberately:** Cargo (a workspace is a build file, and
reading one is the thing fmake exists not to do), deriving a cross target
(rustc's triples are not the compiler's, so a cross build with Rust in it asks
for `[toolchain] rust-target` and stops without it), and Rust's own `#[test]`
harness. A `main.rs` beside a `lib.rs` is two crates and fmake
does not make one available to the other — that is a dependency graph, and
`use othercrate::` needs Cargo. It says so rather than leaving you with
rustc's `unresolved import`.

One cost worth knowing: a staticlib bundles rustc's own `core` and `std`
objects, so it is 12MB for a `#![no_std]` crate and around 50MB for one using
`std`. Those objects carry embedded LLVM bitcode, which is the case the
paragraph on stale bfd plugins above is about — on a machine where `nm` cannot
read them, fmake refuses and names an `llvm-nm` that can.

---

## Qt

`Q_OBJECT` in a class is all the declaration Qt needs. No `HEADERS` list, no
`AUTOMOC` switch, no build file.

```sh
$ ls
counter.h  main.cpp
$ fmake
MOC counter.h
[1/2] CXX .fmake/moc/moc_counter.cpp
[2/2] CXX main.cpp
LD  app
* built app
```

moc runs on whatever declares `Q_OBJECT`, `Q_GADGET` or `Q_NAMESPACE`, uic on
whatever a source includes a `ui_*.h` for, rcc on whatever a source opens, and
**the symbols decide what happens next** — the generated object joins the link
because something needs `Counter::staticMetaObject`, not because it is called
`moc_*`. A class no program constructs is moc'd, compiled, and then left out;
`--explain` lists it under *compiled, not linked*. That is stricter than qmake,
which links everything in `HEADERS` whether it is reachable or not.

**Write `Q_OBJECT` in the class**, not a macro of your own that expands to it.
The search is textual, deliberately — it is a marker, not a shape — so a class
that reaches the macro indirectly carries no token to find, and nothing is
generated for it. Where that happens the link fails on a missing vtable, and
fmake names the header and the reason rather than blaming a library.

A class declared inside a `.cpp` works too, on Qt's own terms: the output is
`foo.moc` and that file must `#include` it. If it doesn't, fmake says so rather
than letting it fail later on an undefined symbol.

**Another build's moc output is left where it lies.** Since fmake runs moc
itself, from the headers in the tree, a `moc_*.cpp` left behind by qmake or
CMake is a second copy of something already in the plan and is never what a
link is missing. It matters because every file moc writes defines the same five
functions, so a single unresolved meta-object symbol looks like a match for all
of them at once — 55 of them, in the tree this was found in. The banner moc
writes at the top of its output is what identifies them; a name pattern would
be a convention and a directory would be a guess.

**One copy fmake cannot ignore for you**, and it says so rather than letting it
pass: a `moc_widget.cpp` or `widget.moc` sitting *beside* the source that
includes it. A quoted include is resolved in the including file's own directory
before any `-I`, so that file is what the compiler reads and the one fmake
generated is never opened. While the two agree it builds and runs correctly,
which is why it hides; where the copy has drifted, the meta-object describes
the older class and the program fails at run time with `No such method`.
Removing the copy is the fix — excluding it, or having git ignore it, changes
nothing, because the include is resolved by the compiler and not by fmake.

All three tools are found through pkg-config, so they match the Qt being
linked rather than whatever happens to be on `$PATH` — on Debian none of them
is. Override with `[toolchain] moc` / `uic` / `rcc`, or `$MOC` / `$UIC` /
`$RCC`.

**`uic` runs on the same principle.** `#include "ui_thing.h"` naming a header
that exists nowhere, with a `thing.ui` that would produce it, is the source
asking for it.

```sh
$ ls
main.cpp  thing.ui
$ fmake
UIC thing.ui
[1/1] CXX main.cpp
LD  app
* built app
```

So a `.ui` nobody includes is not built, and a `ui_thing.h` you committed
yourself is left alone rather than overwritten. Two `thing.ui` in one tree are
refused by name: an unqualified include cannot say which you meant.

**`rcc` is decided by what you open.** A resource registers itself from a
static constructor, so no symbol ever refers to the generated object — but a
`.qrc` declares the paths it provides, and code that uses one names it:

```
resources.qrc declares  /fonts/Lato-Light.ttf
aboutdialog.cpp says    ":/fonts/Lato-Light.ttf"
```

That is per file, so each program gets the resources *it* opens and not the
other program's. Directory prefixes count, since `":/icons/" + name` is how
most code names one, and `Q_INIT_RESOURCE(foo)` counts outright. A `.qrc`
nothing opens is not built.

This is textual evidence rather than proof — a path assembled with no `":/…"`
literal at all leaves nothing to go on, and then you want `--force-link`.
QML type registration is not handled.

Tried on qView (33 TUs, 15 `Q_OBJECT` classes, 7 `.ui` files, 1 `.qrc`): it
builds and runs on two excludes and three `-D`s, with **no build file and
nothing about Qt**. fmake generated the same 15 moc files as CMake's AUTOMOC,
the same 7 ui headers, and embedded the resource. It is slower on a clean
build (39s against 27s) because CMake concatenates all moc output into one
translation unit where fmake compiles one per class.

Also run over **Qt's own widgets examples — 74 programs, 201 sources**, each
built with no configuration: 66 built. Of the rest, five share a helper in a
sibling directory (build the parent instead), two need Qt private headers, and
one is QNX-only.

The case this is best at is a tree of many small programs over one shared body
of Qt code — each TU compiled once, each program linked to its own closure.
On Qt's `painting` examples that is exactly what happens: `arthurwidgets.cpp`
is compiled once and linked into every program reaching it. The limit is a
tree whose sibling programs reuse a class name — three of those examples each
define a `Window`, which is genuinely ambiguous, and needs
`[target.*] sources`.

---

## situ schemas

A `.situ` file describes a wire format once, and situ's `situc` turns it into
C. fmake treats that the way it treats `Q_OBJECT`: a schema, and a source
including the header its name implies, is the whole declaration.

```sh
$ ls **/*.situ **/*.c
example/bmp/bmp.situ  runtime/c/situ.c  test/test_bmp.c
$ fmake test
SITU example/bmp/bmp.situ
[1/3] CC  .fmake/situ/bmp.c
[2/3] CC  runtime/c/situ.c
[3/3] CC  test/test_bmp.c
LD  test_bmp
* built test_bmp

RUN test_bmp
* 1 test passed
```

**Which schemas, decided by what includes their header.** A tree of schemas
is a library a program takes two from, so compiling all of them would report
errors about formats nobody here parses. situ's own tree carries 37 and its C
suite reaches 11; the rest are named as skipped under `-v` and left alone.

**Two schemas declaring the same construct are not an ambiguity.**
`.fmake/situ/bmp.c` exists *because* something included `bmp.h`, so it is
never a candidate for a program that did not — which is what makes the
hand-written per-test object list unnecessary.

**fmake knows the shape, not the flags.** `situc build` has options that
change which files come out, and `--layer` is the one that matters: fmake
passes what `[situ] flags` says and never invents a rung. `[toolchain]
situc` names the compiler; without it, `bin/situc` in the tree being built
is used when there is one, and failing that one on `$PATH` — the tree's
first, because situ's own tree holds both the schemas and the compiler
they were written for, and an older situc on the path cannot read them.

**Two commands are understood, because a schema compiles to two things.**
`situc build` writes the accessors over the bytes and `situc gen-derived`
writes the implementations of the codecs the schema describes — nothing
supplies those, the same text the accessors came from does. A schema with
nothing derived still gets a translation unit, and nothing reaches it, so it
is never compiled.

**Where it stops.** `gen-checks`, `gen-fuzz`, `gen-tests` and
`gen-codec-tests` emit *programs that test the schema* rather than the
schema's own code, and a build system that conjures test programs nobody
asked for is inventing work — those are `[generate]`'s to declare. A suite
that compiles each test twice, checked and released, is two targets over one
source, which fmake still has no way to say. On situ's own tree `fmake test`
builds and runs all twelve programs with no configuration at all, resolving
cmocka from the symbols.

---

## Commands

```
fmake                    build every program in the tree
fmake myapp              build one
fmake flash              run a .PHONY rule from fmake.mk
fmake --explain          print every decision and why
fmake --compile-commands write compile_commands.json for clangd
fmake --install          install artifacts and @headers
fmake --eject > Makefile leave, taking the build with you
fmake --eject deb        write debian/ and a Makefile; make deb builds the package
fmake --eject ebuild     write gentoo/<category>/<name>/ and the Makefile
fmake --eject apk        write alpine/APKBUILD and the Makefile; abuild does the rest
fmake --release          everything downloadable, with checksums, and a page
fmake --arch arm64       build for another architecture, into build-aarch64/
fmake --clean            remove .fmake/
fmake -i                 answer what it will not guess, once
```

**`-i` is for a build that has stopped on something fmake refuses to
decide.** Two files defining one symbol is the case: fmake links whatever
defines a symbol something needs, and with two definitions it will not
choose. It already prints the stanza that settles it; `-i` puts the same
question to you and writes the answer into `fmake.toml`, with a paragraph
saying what the collision was, where the suggestion came from and what
naming `sources` gives up — because the person who reads that file next is
usually not the person who wrote the project.

It asks nothing when stdin is not a terminal, which is what keeps it out of
CI and out of a Makefile recipe, and it is refused outright alongside
`--explain`, `--eject` and `-n`, none of which build anything. The build
still stops after an answer is recorded: the answer is for the next run, and
one worth recording is worth reading before it is built on.

Every flag the program accepts, which is the same list `--man` and
`--completion` are generated from:

| Flag | |
|---|---|
| `-C DIR` | build the tree rooted here |
| `-j N` | parallel compile jobs (default: cpu count, and twice that where icecream takes some of them) |
| `--share COMMAND` | run a make, or another build, with its C and C++ compiles sent through icecream; see [Sharing compiles with other machines](#sharing-compiles-with-other-machines) |
| `-o DIR` | where to put the artifacts |
| `-p NAME` | build profile from `[profile.NAME]` |
| `-n` | print commands, run nothing, and change nothing in the tree — with `--install`, print the install plan without building for it |
| `-B` | ignore the cache and rebuild |
| `-i` | ask about what fmake will not guess, and write the answers into `fmake.toml` |
| `--cflags 'FLAGS'` | replace the default `-Os`; overrides file directives |
| `--ldflags 'FLAGS'` | extra link flags |
| `--arch NAME` | build for an architecture (`aarch64`, `arm64`, `riscv64`…); the cross compiler is found by asking `dpkg-architecture` and reading PATH, and binaries land under `build-<arch>/` unless `-o` says otherwise |
| `--os NAME` | build for an operating system (`windows`, `macos`, `freebsd`…); the cross compiler is found on PATH by its name, for this machine's architecture unless `--arch` says otherwise, and binaries land under `build-<os>-<arch>/` unless `-o` says otherwise |
| `--explain` | print every decision and why, and build nothing; the argv block shows the first two compile commands per target and says so, since `--compile-commands` is what answers for a particular file |
| `--compile-commands [PATH]` | write a clangd compilation database (default `compile_commands.json`) of every compile, and build nothing; the entries are the exact commands fmake compiles with |
| `--release` | build, then write `release/`: source tarball from git, with each vendored submodule at the commit its gitlink pins, binary tarball, the `.deb` built from that tarball where `debian/` is committed, the ebuild and the APKBUILD, `SHA256SUMS`, and an `index.html` with the README rendered through pandoc where it is installed |
| `--eject [make\|make-fragment\|ninja\|deb\|ebuild\|apk]` | write a build file to stdout; `make-fragment` is includable by an existing Makefile; `deb` writes `debian/` and a Makefile into the tree, `ebuild` writes `gentoo/<category>/<name>/` and the Makefile, `apk` writes `alpine/APKBUILD` and the Makefile |
| `--force-link SRC` | link a file no symbol reaches |
| `--widen-all` | compile the whole tree before deciding the link set |
| `--no-submodules` | do not fetch the git submodules this tree vendors |
| `--no-libs` | resolve no libraries; pass every `-l` yourself |
| `--run FILE` | build FILE and run it, passing what follows as its arguments |
| `--install` | build, then install the artifacts and their `@headers` |
| `--uninstall` | remove exactly those files again, and nothing else |
| `--prefix` / `--destdir` | install paths |
| `--clean` | remove `.fmake/` |
| `--man` | write the manual page as roff, for packaging |
| `--completion [bash]` | write a shell completion |
| `--doxygen-aliases` | write an ALIASES block, so Doxygen renders the directives instead of warning about them |
| `--features` | list the directive names, directive values and `fmake.toml` keys this copy understands, so a tree can ask rather than build a fixture |
| `-V` | print the version |
| `-h` | the same list as this table, from the program |
| `-v` / `-q` | more / less output |

`$CC`, `$CXX`, `$AR`, `$NM`, `$CFLAGS` and `$LDFLAGS` are honoured and win over
the config file.

**`-C DIR` moves the whole tree, including where `VERSION` and `fmake.toml`
are looked for.** Both are read from the directory being built and nowhere
else, so a project whose sources are in `src/` and whose `VERSION` and
config sit at the repository root gets neither from `fmake -C src`. That is
deliberate — an `exclude` written against the repository root means nothing
from inside `src/`, and `$file()` refuses a path leaving the tree — but
fmake no longer does it quietly: a `VERSION` or an `fmake.toml` one
directory above the build root is named as being there and unread, provided
that directory is a repository root. Building from the root instead, with
whatever `exclude` that needs, is the way to have them apply.

The packaging paths — `--eject deb`, `ebuild`, `apk` and `--release` — do
the same thing one step harder: they name that `VERSION` and still refuse
to build from it. A wrong version in a message misleads a reader, while a
package carrying one ships a number belonging to another project, so those
take it from the tree they were given or they stop.

A later build of a release, `1.02-015`, is spelled the way each packager
accepts it, since neither Portage nor abuild allows that hyphen: the
ebuild and the APKBUILD say `1.02_p15`, which sorts after 1.02 and
before 1.03, and keep `1.02-015` as `MY_PV` and `_pkgver` for the
tarball's name and directory. In `[gentoo] src-uri` and `[alpine]
source`, `${PV}` and `$pkgver` become those. A Debian package keeps
`1.02-015`, the version the program prints, with source format `1.0`,
because `3.0 (native)` refuses a hyphen.

**`-flto` works with both compilers**, and the closure is unaffected —
symbols are symbols. GCC's LTO objects are ordinary ELF; clang's are pure
bitcode, which `nm` reads only where `LLVMgold.so` is installed as a BFD
plugin. Where it is not, fmake says so and names `llvm-nm` rather than
letting a file that reads as defining nothing quietly drop out of the link.

**A plugin that is present but stale is the harder half**, and it is checked
now. An ELF object carrying an `.llvmbc` section — every `std` object rustc
ships is one — gets claimed by that plugin, and if the plugin is older than
the compiler that wrote the file it fails, at which point `nm` reports *no
symbols* and exits 0 rather than falling back to the ELF symbol table beside
it. fmake refuses instead of believing it, quotes what `nm` said, and names
the `llvm-nm` the plugin's own `Producer:` field points at.

**Project-wide compile flags go on the link line too**, which is what makes
`--coverage`, `-pg` and `-fopenmp` work — each is an instrumentation *and* a
runtime, and the compiler links the runtime only if it sees the flag again
at link time. Per-file `@cflags` are not on it, and must not be: those
belong to one translation unit, which is why `@ldflags` exists separately.

**Three switches, spelled as the sibling projects spell them:**

| | |
|---|---|
| `DEBUG=1` | `-Og -g` instead of `-Os`. A debug build rather than a release carrying symbols. |
| `SANITIZE=1` | adds `-fsanitize=address,undefined -fno-omit-frame-pointer`, to the compile **and the link** |
| `COVERAGE=1` | adds `--coverage` (gcov instrumentation), to the compile **and the link**; `-Cinstrument-coverage` for a crate |

They are independent — `SANITIZE=1` alone sanitizes a release build, which
is the build you ship, and `COVERAGE=1` is what the eight trees that run
`make coverage` want, usually with `DEBUG=1` so a profile line maps to
source. `0` and empty mean off. `--cflags` cannot drop the sanitizer or
the coverage flag, though a file's own `@cflags` still can, since a
`-fno-sanitize=` written next to the code is someone saying they know about
that file.

You do not have to clean between them. Objects are keyed on the whole
configuration, so each flavour gets its own directory and a sanitized
object can never be linked into a plain build — the failure that makes
hand-written Makefiles tell you to `make clean` when you change these.

**They survive `--eject`.** The emitted Makefile carries both switches, so
`make DEBUG=1`, `make SANITIZE=1` and `make COVERAGE=1` mean there what
they mean here — `0` and empty included. The emitted test is `$(filter-out 0,$(DEBUG))` rather
than `ifdef DEBUG`, which is the idiom everyone reaches for and would make
`DEBUG=0` mean *on*. The ejected file is the same either way, so ejecting
while sanitizing does not bake a sanitizer into it.

### Sharing compiles with other machines

Where [icecream](https://github.com/icecc/icecream) is installed and its
daemon is running, fmake hands it every C and C++ compile, and says so:

```
* compiling through icecream, 48 at once (ICECC=no keeps them on this machine)
```

Links, assembly, Rust, C++ modules and cross compiles stay here, and so does
everything when `$SOURCE_DATE_EPOCH` is set, since gcc's debug information
differs with the machine that compiled it. `-n` and `--explain` print the
compiler's own command, which is the one to paste.

A build that is not fmake's gets the same from `--share`:

```
$ fmake --share make -j40
```

It puts compilers of its own first in PATH, kept in `~/.cache/fmake/share`,
and becomes the command. They also name the object in the dependency file,
which icecream loses and make needs to notice a changed header, and link with
mold where it is installed (`FMAKE_LD=ld` does not). Without icecream the
command runs as it is. A Makefile can ask for them itself:

```make
SHARE := $(shell command -v fmake >/dev/null && fmake --share 2>/dev/null)
ifneq ($(SHARE),)
export PATH := $(SHARE):$(PATH)
endif
```

---

## The exit

A tool this opinionated has to be leaveable, which is what `--eject` above
is for. The fragment form sets no default goal, names its aggregate rules
`fmake-all` and `fmake-clean`, and prefixes every variable it owns with
`FM_`, so your `CFLAGS` cannot silently replace the flags fmake worked out;
`CC`, `CXX` and `AR` stay yours and are set with `?=`.

**You leave with the install too.** The ejected Makefile carries an
`install` target — `fmake-install` in the fragment — putting programs in
`$(BINDIR)`, libraries in `$(LIBDIR)` and your `@headers` in
`$(INCLUDEDIR)`, all under `$(DESTDIR)`:

```sh
make install DESTDIR=$PWD/stage PREFIX=/usr
```

`PREFIX`, `BINDIR`, `LIBDIR`, `INCLUDEDIR` and `DESTDIR` are the GNU names
and are yours to set, like `CC` — all `?=`, so a parent Makefile or a
package build wins without editing the file. Anything you put in
`[install]` becomes the default they start from.

`make uninstall` is the inverse, and it names its files one by one for the
same reason `clean` does — a target everybody runs without reading must not
be able to remove something it did not put there. No wildcards, and the
directories are left alone.

`--eject ninja` has both. Ninja cannot set a variable on the command
line, so the recipe reads the same five names from the environment:

```sh
DESTDIR=$PWD/stage PREFIX=/usr ninja install
```

All three install the same set, to the same paths with the same modes,
because all three read one list rather than three.

**What cannot be ejected, said rather than emitted.** Make has no way to
name a path containing whitespace, `$`, `#` or `:` — each fails differently
and none of them fails at the moment the file is written — so ejecting a
Makefile for one is refused, naming the character, and `--eject ninja`
expresses all four. A path *beginning* with `-` is refused by both: a
compiler reads it as an option, `--` is not accepted by gcc, and both tools
canonicalise a `./` prefix away, so nothing can be written instead. fmake
itself builds such a tree, because it passes absolute paths.

Flags are quoted on the way out, which matters for the ordinary case of a
define carrying a string: `[project] defines = ['NAME="$root"']` reaches the
compiler as one argument here and did not survive an unquoted trip through a
recipe's shell.

---

## Why you might keep your Makefile

The honest answer, from projects that evaluated fmake against real trees and
said no.

**Compiling is often the easy part.** One project's top-level Makefile
applies four patches to a vendored submodule and fails loudly if any stops
applying, cross-builds for two Android ABIs, stages fonts into an APK,
builds two `.deb`s with dependencies derived by `dpkg-shlibdeps`, and runs
six gates. fmake replacing the compile step would leave all of that in
place. That is a fair trade only if the compile step is where the trouble
is — and there, it was not.

**Conventions a generator cannot know.** A project whose `DEBUG` and
`SANITIZE` are tested for being *set*, never for a value, and given no
default anywhere, because a default would make them permanently on. That
agreement is shared across sibling projects so moving between them costs
nothing, and `CFLAGS=...` on a command line is not the same affordance.

**Flags that are load-bearing.** Nine warning flags described in a
Makefile's own comments as *"not decoration: this code parses bytes from a
socket into indices, and every one of them has caught something in code
shaped like this."* fmake will not invent those. Put them in
`[project] cflags` and they are yours again, but the moment to notice is
when you eject, not later.

Two things on that list used to be here and are not any more. A stamp file
recording the flags every object depends on is unnecessary: the object cache
is keyed on the whole configuration. A test that needs an argument is
`test-args`. Both were reported as reasons to keep a hand-written build, and
both were reasonable ones.

---

## Where it fits

### Two strengths that are easy to miss

- **Installing a library that works afterwards.** `--install` places the
  artifact and its `@headers`, and shared libraries carry a `SONAME`, so a
  consumer that links yours by path — which is what CMake does by default —
  records the library's name rather than your staging directory.
- **Prebuilt archives you ship.** A `.a` in the tree is a provider of symbols
  like any object: `nm` reads it, the closure links it if something needs it
  and leaves it alone if nothing does, and it is placed after every object
  where a static archive has to go. Two or more get a group, so a cycle
  between them resolves without naming one twice.

### What it is not for

- **Working out a configure step for itself.** Symbol inference answers
  *what do I link*; it cannot answer *what do I compile*, because when a
  library is absent there is no call to infer from. The commonest shape is
  declared rather than inferred: `@pkg_optional sodium defines HAVE_SODIUM`
  defines the macro for the whole tree when pkg-config finds the library and
  leaves it undefined when it does not, which is the answer a `configure`
  run would have reached. What has no equivalent here is a probe with no
  package behind it — compiling a snippet to see whether a function exists
  or what size a type is.
  Where a program has such a step of its own, run that and then fmake: a
  `config.h` that `./configure`, `meson setup build` or `cmake -B build`
  wrote is used from where it was written, and the macros that build passes
  are listed for `fmake.toml`.
- **Fetching dependencies.** It builds what is there and finds libraries
  already installed. It is not a package manager.
- **C++20 header units and `import std;`.** Named modules are built --
  see [C++20 modules](#c20-modules) -- but `import "a.hpp";` and a
  standard library shipped as a module are not.
- **MSVC.** Windows means mingw or clang: `cl.exe` has another command line,
  another object format and no `nm`.
- **Languages other than C, C++, assembly and Rust.** `.s` and `.S` are built;
  `.asm` is not, being nasm or masm syntax rather than another suffix for
  this assembler.
- **Logic.** There is deliberately no `fmake.py` and nowhere to put code. If
  something genuinely needs a program, a rule can call one.

Cross-compiling works and answers for the target machine. Windows has been
built with real mingw-w64 and run under wine, Qt applications included.
macOS has been linked with `ld64.lld` against Qt's own frameworks and macOS's
real headers, and neither those programs nor fmake itself have run on a Mac.
fmake itself has run on Windows under wine, with Python 3.12 and Qt's MinGW,
and hosted on Windows 11 itself, in a virtual machine with a TPM and Secure
Boot.

---

## Pitfalls

Most of these announce themselves — a refusal or a link error naming the
cause, which is the design intent. **Two do not**, and they are marked ⚠
below: those are the ones that can produce a build that looks fine and is
not.

**A program named after a directory that already exists.**
`tool/main.c` builds `<project>-tool`, so it no longer meets `tool/`; a
file named like some other directory still can. `bin/tool.c` wants to be
`tool` while `tool/` exists, and is renamed `<project>_tool` with a note
saying so. Where even that is taken -- `demo/main.c` in a project called
`demo` --

```
!!! target 'demo' (from demo/main.c) would be written over a directory of that name.
```
Use `-o build` to put artifacts elsewhere, or `@target` to rename it.

**Two programs in one tree defining the same class.** Three sibling examples
each with their own `Window` gives `Window::Window()` three strong providers,
and fmake refuses to guess which belongs to which program. It is right — the
tree really is ambiguous — but it does not leave you there: it names the file
the include graph reaches from each program and prints the
`[target.NAME] sources = [...]` stanza that settles it, for every affected
target at once. Paste and build. (Generated files such as moc output are not
in that list and do not need to be — a declared target still gets its own.)

**Code nothing references.** Constructor-registered plugins, test cases
registered by a macro. Nothing refers to them, so the closure correctly drops
them — and says so: `not compiled: nothing reaches it`. `@sources` in a source
file, or `--force-link`, asserts them into the build.

**A file that stands in for a library, linked in its place.** A file that
defines `close()`, or any name the C library also provides, is a tree file
like any other, and fmake's rule is that the tree beats the library — so an
`LD_PRELOAD` shim or a test double loose in the tree is linked into a program
that meant to call the real one. fmake says so, naming the file, the symbol,
the program and what pulled it. The painless fix is where the file lives: a
double under `tests/` that stands in for a library function is kept out of
every non-test program automatically, and linked only where a test pulls it.
If the override is deliberate — a project genuinely replacing `close()` —
that is what it does, and `[project] exclude` in `fmake.toml` silences the
note.

**⚠ A Qt resource whose path is assembled with no literal.** rcc is decided by
the `":/..."` paths your code names. If a path is built entirely at runtime
(`base + "/" + name`, with `base` from a variable) and there is no
`Q_INIT_RESOURCE` either, there is no evidence: the resource is left out, the
program links cleanly, and it fails when it asks for the file.

Add `Q_INIT_RESOURCE(app);` — one line, Qt's own mechanism, and the exact
signal fmake wants. `--force-link` does *not* help here: with no evidence rcc
never ran, so there is no generated source to force.

This is the one place fmake reasons from what the source appears to say
rather than from what the compiler produced, and it is the only pitfall in
this list that can reach a user.

**⚠ `--cflags` replaces the defaults, it does not add to them.**
`--cflags -O0` builds with `-O0` alone — no `-Os`, and no `-Og -g` even
under `DEBUG`. That is what makes it able to override a file's own
`@cflags`, and it is not an error, so nothing will tell you. `$CFLAGS`
replaces them too. Only `[project] cflags` in `fmake.toml` **adds** — with
it, `-Wall` builds with `-Os -Wall`.

**Generated headers other than `ui_*.h`, Qt D-Bus', Wayland's, protobuf's, GLib's and
bison's.** A header produced by your own
generator has to be declared with a `[generate.*]` rule or a pattern rule in
`fmake.mk`; the include scan cannot follow what does not exist yet.

**Whitespace in paths.** `--eject` refuses to write a Makefile, because Make
cannot express it. `--eject ninja` can.

**The first build compiles a little more than `make` would.** Files the
include graph missed are found by compiling them and reading their symbols,
so some of that work is discovery. Measured on Angband — 168 sources — the
include graph proposes 122, 151 are compiled and 150 are linked: **one wasted
file**. A large tree of loosely-coupled files with one small binary, which
sounds like the bad case, is the best one: 201 sources, two compiled. It is
bounded by the tree, cached afterwards, and the resolved set is remembered
for next time.

**A big single Qt application builds slower than CMake.** CMake concatenates
every moc output into one translation unit; fmake compiles one per class,
which is what lets it drop the classes a program never constructs. On one
binary that trade is a loss — measured at 39s against 27s on a 33-file app.

---

## Licence

GPL-3.0-or-later. Copyright (C) 2026 Nabeel Sowan <nabeel@vibes.se>.

`fmake -V` prints the version, a content hash, the copyright line and
the licence, and `fmake --man` carries the last two in its COPYRIGHT
section. The content hash, on the second line, is the first eight hex
digits of the SHA-256 of that file from its second line on, and is not a
git commit. It says whether two copies are the same build, such as an
installed fmake and a clone run in place; the first line is left out
because installing rewrites it.

---

## Design notes

`project.md` records why it works the way it does, including the things that
were tried and rejected — the include-graph rule that fails on ordinary code,
the weak-symbol resolution that took three corrections, and the passes where
the design was checked against itself and lost.

`./selftest` runs the suite: one case per claim the design makes, each verified
to fail when the behaviour it guards is removed.
