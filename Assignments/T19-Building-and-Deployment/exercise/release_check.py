"""
Exercise 19 - release_check.py: Is This Project Ready to Ship?
==============================================================
A build takes minutes. Finding out AFTER it that the version is "1.0",
the icon is missing or the app still talks to 127.0.0.1 wastes them,
and some mistakes (a keystore packaged INTO the app) are worse than
slow. This tool checks a Flet project in a second, before you build.

    python exercise/release_check.py exercise/habits             the report
    python exercise/release_check.py exercise/habits --bump patch   1.0.0 -> 1.0.1, build 1 -> 2
    python exercise/release_check.py --test                     check YOUR functions (10 checks)

    PART A - the checks (no Flet, no screen)
        Finish A1-A9, then run --test. All 10 checks must PASS.

    PART B - ship the habit tracker (README, Part B)
        Use this tool on exercise/habits until it says "Ready to build".

Python 3.10 has no tomllib; flet-cli installs `tomli`, which is the same.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib
except ImportError:                                    # Python 3.10
    import tomli as tomllib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MIN_ICON = 1024
BIG_FILE = 5_000_000                                   # bytes: worth a warning in an app
DEV_HOSTS = re.compile(r"\b(localhost|127\.0\.0\.1|0\.0\.0\.0)\b")
JAVA_KEYWORDS = {
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char", "class", "const",
    "continue", "default", "do", "double", "else", "enum", "extends", "final", "finally", "float",
    "for", "goto", "if", "implements", "import", "instanceof", "int", "interface", "long", "native",
    "new", "package", "private", "protected", "public", "return", "short", "static", "strictfp",
    "super", "switch", "synchronized", "this", "throw", "throws", "transient", "try", "void",
    "volatile", "while", "true", "false", "null",
}


@dataclass(frozen=True)
class Problem:
    level: str            # "error": the build will fail or the app is broken; "warning": you probably don't want it
    message: str


# ===========================================================================
# PART A
# ===========================================================================

# A1 -------------------------------------------------------------------------
def parse_version(text: str) -> tuple[int, int, int]:
    """'1.4.2' -> (1, 4, 2).

    Exactly three whole numbers with dots between them. No leading zeros
    ('1.02.0' is wrong; '0' alone is fine), no 'v', no spaces inside.
    Anything else: ValueError("Use major.minor.patch, like 1.0.0").
    """
    raise NotImplementedError("TODO A1")


# A2 -------------------------------------------------------------------------
def bump_version(version: str, part: str) -> str:
    """The next version: 'patch' 1.4.2 -> 1.4.3, 'minor' -> 1.5.0, 'major' -> 2.0.0.

    Bumping a part sets every part to its right to 0. Any other `part`:
    ValueError. A bad `version`: parse_version's ValueError.
    """
    raise NotImplementedError("TODO A2")


# A3 -------------------------------------------------------------------------
def bundle_id(org: str, project_name: str) -> str:
    """The id the app gets on the phone, as flet build makes it.

        bundle_id("edu.example", "Habit Tracker!")  ->  "edu.example.habit_tracker"
        bundle_id("Edu.Example", "café-app")       ->  "edu.example.cafe_app"

    The name: accents dropped (é -> e), lowercase, every run of other
    characters becomes ONE _, none at the ends. The org: lowercase.
    """
    raise NotImplementedError("TODO A3")


# A4 -------------------------------------------------------------------------
def bundle_id_problems(bid: str) -> list[str]:
    """Why Android or iOS would refuse this id ([] if it's fine).

    At least two parts separated by dots. Each part: not empty, starts with
    a letter, only a-z, 0-9 and _, and not a Java keyword (JAVA_KEYWORDS:
    Android ids are Java package names). One message per bad part:
        'Part "2go" must start with a letter'
        'Part "new" is a Java keyword'
        'Part "my-app" may only use a-z, 0-9 and _'
        'Part "" is empty'
    and 'Use at least two parts, like edu.example.app' when there's one.
    """
    raise NotImplementedError("TODO A4")


# A5 -------------------------------------------------------------------------
def png_size(data: bytes) -> tuple[int, int]:
    """(width, height) of a PNG, read from its header. Not a PNG: ValueError("Not a PNG file").

    A PNG starts with the 8 bytes PNG_SIGNATURE. Bytes 16-19 are the width
    and 20-23 the height, each a big-endian unsigned 32-bit number:
    struct.unpack(">II", data[16:24]).
    """
    raise NotImplementedError("TODO A5")


# A6 -------------------------------------------------------------------------
def icon_problems(assets: Path) -> list[str]:
    """What's wrong with the app's icon ([] if it's fine).

    icon.svg exists: fine. Otherwise icon.png must exist, be a PNG, square,
    and at least MIN_ICON pixels wide. Messages:
        "No assets/icon.png or icon.svg: the app gets Flet's logo"
        "icon.png isn't a PNG file"
        "icon.png is 800 × 600: it must be square"
        "icon.png is 512 × 512: use at least 1024 × 1024"
    """
    raise NotImplementedError("TODO A6")


# A7 -------------------------------------------------------------------------
def dev_urls(source: str) -> list[tuple[int, str]]:
    """Lines that talk to THIS computer: (line number from 1, the line stripped).

    localhost, 127.0.0.1 and 0.0.0.0 (DEV_HOSTS) mean "this computer". In a
    built app on a phone, that's the phone: the server isn't there.
    """
    raise NotImplementedError("TODO A7")


# A8 -------------------------------------------------------------------------
def check_project(folder: Path) -> list[Problem]:
    """Every problem found in a Flet project folder, errors first, in this order:

    errors:
      - no pyproject.toml ("No pyproject.toml in <folder>"): return at once
      - [project] has no name ("[project] needs a name")
      - [project] version missing or bad ("version: Use major.minor.patch, like 1.0.0")
      - no dependency starting with "flet" ("Add flet to [project] dependencies")
      - [tool.flet] build_number present but not a whole number >= 1
        ("build_number must be a whole number, 1 or more")
      - each bundle_id_problems() message, as "Bundle id <id>: <message>"
      - no <app path>/<module>.py ("No src/main.py: flet build has nothing to start")
        (app path: [tool.flet.app] path, default "."; module: [tool.flet.app]
        module, default "main", with or without .py)
      - each *.jks or *.keystore file inside the app path
        ("<relative path> is a signing key: it would be packaged INTO the app")
    warnings:
      - flet dependency not pinned with == ("Pin flet: flet==<version>")
      - no [tool.flet] product ("No product name: the icon will say <name>")
      - no [tool.flet] org ("No org: the bundle id will start with com.flet")
      - no build_number ("No build_number: every build will be build 1")
      - each icon_problems() message, for <app path>/assets
      - each dev_urls() line in every .py file in the app path, as
        "<relative path>:<line>: talks to this computer: <line>"
      - each file over BIG_FILE bytes in the app path ("<relative path> is 12.3 MB")
    Files and folders whose names start with "." or are __pycache__ are
    skipped: flet build skips them too.
    """
    raise NotImplementedError("TODO A8")


def packaged_files(app_path: Path):
    """Every file flet build would package from app_path (hidden ones and __pycache__ skipped)."""
    if not app_path.is_dir():
        return
    for path in app_path.iterdir():
        if path.name.startswith(".") or path.name == "__pycache__":
            continue
        if path.is_dir():
            yield from packaged_files(path)
        elif path.is_file():
            yield path


# A9 -------------------------------------------------------------------------
def next_release(pyproject_text: str, part: str) -> str:
    """The same pyproject.toml text with the version bumped and build_number + 1.

    Change ONLY the two lines `version = "..."` (the first one in the file)
    and `build_number = N`, keeping everything else, comments included, so
    the file still looks the way you wrote it. No version line or no
    build_number line: ValueError.
    """
    raise NotImplementedError("TODO A9")


# ===========================================================================
# The command line (provided)
# ===========================================================================

def report(folder: Path) -> int:
    problems = check_project(folder)
    errors = [p for p in problems if p.level == "error"]
    for p in problems:
        print(f"  {'ERROR  ' if p.level == 'error' else 'warning'}  {p.message}")
    if errors:
        print(f"\n{len(errors)} error(s): fix them before you build.")
        return 1
    print(("\n" if problems else "") + "Ready to build" + (" (read the warnings)" if problems else "") + ".")
    return 0


def bump(folder: Path, part: str) -> int:
    path = folder / "pyproject.toml"
    old = path.read_text(encoding="utf-8")
    new = next_release(old, part)
    path.write_text(new, encoding="utf-8")
    data = tomllib.loads(new)
    print(f"Now version {data['project']['version']}, build {data['tool']['flet']['build_number']}.")
    return 0


# ===========================================================================
# Self-test (provided):  python exercise/release_check.py --test
# ===========================================================================

def _png(width: int, height: int) -> bytes:
    """A PNG header with a size (enough for png_size; not a whole picture)."""
    return PNG_SIGNATURE + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00"


GOOD_PYPROJECT = '''[project]
name = "habits"
version = "1.0.0"   # what users see
dependencies = ["flet==1.1.4"]

[tool.flet]
org = "edu.example"
product = "Habits"
build_number = 3    # +1 every build

[tool.flet.app]
path = "src"
'''


def _project(tmp: Path, pyproject: str = GOOD_PYPROJECT, files: dict | None = None) -> Path:
    folder = tmp / f"p{len(list(tmp.iterdir()))}"
    (folder / "src" / "assets").mkdir(parents=True)
    (folder / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    defaults = {"src/main.py": "import flet as ft\n", "src/assets/icon.png": _png(1024, 1024)}
    for rel, content in {**defaults, **(files or {})}.items():
        if content is None:
            continue
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return folder


def _test():
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, True, ""))
        except NotImplementedError as e:
            results.append((name, False, f"not done yet ({e})"))
        except AssertionError as e:
            results.append((name, False, str(e) or "wrong answer"))
        except Exception as e:
            results.append((name, False, f"{type(e).__name__}: {e}"))

    def raises(fn, *args):
        try:
            fn(*args)
        except ValueError:
            return True
        return False

    def a1():
        assert parse_version("1.4.2") == (1, 4, 2), "1.4.2"
        assert parse_version("0.10.0") == (0, 10, 0), "0.10.0"
        for bad in ["1.0", "v1.0.0", "1.02.0", "1.0.0.1", "1.a.0", "", "1. 0.0", "-1.0.0"]:
            assert raises(parse_version, bad), f"{bad!r} should be a ValueError"

    def a2():
        assert bump_version("1.4.2", "patch") == "1.4.3"
        assert bump_version("1.4.2", "minor") == "1.5.0", "minor resets patch"
        assert bump_version("1.4.2", "major") == "2.0.0", "major resets minor and patch"
        assert bump_version("0.9.9", "patch") == "0.9.10"
        assert raises(bump_version, "1.4.2", "build"), "an unknown part is a ValueError"

    def a3():
        assert bundle_id("edu.example", "habits") == "edu.example.habits"
        assert bundle_id("edu.example", "Habit Tracker!") == "edu.example.habit_tracker"
        assert bundle_id("Edu.Example", "café-app") == "edu.example.cafe_app"
        assert bundle_id("edu.example", "  my--new   app ") == "edu.example.my_new_app"

    def a4():
        assert bundle_id_problems("edu.example.habits") == []
        assert bundle_id_problems("edu.example.app_2") == []
        assert bundle_id_problems("habits") == ["Use at least two parts, like edu.example.app"]
        assert bundle_id_problems("edu.example.2go") == ['Part "2go" must start with a letter']
        assert bundle_id_problems("edu.new.app") == ['Part "new" is a Java keyword']
        assert bundle_id_problems("edu.my-app") == ['Part "my-app" may only use a-z, 0-9 and _']
        assert bundle_id_problems("edu..app") == ['Part "" is empty']
        assert bundle_id_problems("Edu.App") == ['Part "Edu" may only use a-z, 0-9 and _',
                                                 'Part "App" may only use a-z, 0-9 and _']

    def a5():
        assert png_size(_png(1024, 768)) == (1024, 768)
        assert png_size(_png(70000, 1)) == (70000, 1), "4 bytes each: not just 2"
        assert raises(png_size, b"GIF89a" + bytes(30)), "a GIF isn't a PNG"
        assert raises(png_size, PNG_SIGNATURE), "too short to have a size"

    def a6():
        with tempfile.TemporaryDirectory() as t:
            assets = Path(t)
            assert icon_problems(assets) == ["No assets/icon.png or icon.svg: the app gets Flet's logo"]
            (assets / "icon.png").write_bytes(_png(800, 600))
            assert icon_problems(assets) == ["icon.png is 800 × 600: it must be square"]
            (assets / "icon.png").write_bytes(_png(512, 512))
            assert icon_problems(assets) == ["icon.png is 512 × 512: use at least 1024 × 1024"]
            (assets / "icon.png").write_bytes(b"not a picture at all")
            assert icon_problems(assets) == ["icon.png isn't a PNG file"]
            (assets / "icon.png").write_bytes(_png(2048, 2048))
            assert icon_problems(assets) == []
            (assets / "icon.png").write_bytes(b"broken")
            (assets / "icon.svg").write_text("<svg/>")
            assert icon_problems(assets) == [], "an svg icon wins"

    def a7():
        source = 'API = "http://127.0.0.1:8000"\nok = "https://api.example.edu"\n\n  host = "localhost"  \nx = "0.0.0.0"\ny = "127.0.0.10"\n'
        assert dev_urls(source) == [(1, 'API = "http://127.0.0.1:8000"'), (4, 'host = "localhost"'), (5, 'x = "0.0.0.0"')]
        assert dev_urls("") == []

    def a8_clean():
        with tempfile.TemporaryDirectory() as t:
            assert check_project(_project(Path(t))) == [], "a good project has no problems"
            assert check_project(Path(t) / "nothing") == [Problem("error", f"No pyproject.toml in {Path(t) / 'nothing'}")]

    def a8_problems():
        with tempfile.TemporaryDirectory() as t:
            bad = GOOD_PYPROJECT.replace('version = "1.0.0"', 'version = "1.0"').replace(
                'org = "edu.example"', 'org = "edu.new"').replace('"flet==1.1.4"', '"flet>=1.1"').replace(
                'product = "Habits"\n', "")
            folder = _project(Path(t), bad, {
                "src/main.py": None, "src/app.py": 'URL = "http://localhost:8000"\n',
                "src/keys/upload.jks": b"secret", "src/.flet/big.db": bytes(BIG_FILE + 1),
                "src/assets/icon.png": _png(512, 512)})
            got = [(p.level, p.message) for p in check_project(folder)]
            want = [
                ("error", "version: Use major.minor.patch, like 1.0.0"),
                ('error', 'Bundle id edu.new.habits: Part "new" is a Java keyword'),
                ("error", "No src/main.py: flet build has nothing to start"),
                ("error", "src/keys/upload.jks is a signing key: it would be packaged INTO the app"),
                ("warning", "Pin flet: flet==<version>"),
                ("warning", "No product name: the icon will say habits"),
                ("warning", "icon.png is 512 × 512: use at least 1024 × 1024"),
                ("warning", 'src/app.py:1: talks to this computer: URL = "http://localhost:8000"'),
            ]
            missing = [w for w in want if w not in got]
            extra = [g for g in got if g not in want]
            assert not missing and not extra, f"missing {missing}, unexpected {extra}"
            assert [lvl for lvl, _ in got] == sorted([lvl for lvl, _ in got]), "errors come before warnings"

    def a9():
        new = next_release(GOOD_PYPROJECT, "minor")
        assert 'version = "1.1.0"   # what users see' in new, "version bumped, comment kept"
        assert "build_number = 4    # +1 every build" in new, "build number + 1, comment kept"
        assert new.replace('"1.1.0"', '"1.0.0"').replace("= 4 ", "= 3 ") == GOOD_PYPROJECT, "nothing else changed"
        assert raises(next_release, GOOD_PYPROJECT.replace("build_number = 3", ""), "patch"), "no build_number"

    for name, fn in [("A1 parse_version", a1), ("A2 bump_version", a2), ("A3 bundle_id", a3),
                     ("A4 bundle_id_problems", a4), ("A5 png_size", a5), ("A6 icon_problems", a6),
                     ("A7 dev_urls", a7), ("A8 check_project: a good project", a8_clean),
                     ("A8 check_project: a bad project", a8_problems), ("A9 next_release", a9)]:
        check(name, fn)
    for name, ok, why in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n        {why}"))
    passed = sum(ok for _, ok, _ in results)
    print(f"\n{passed}/{len(results)} checks passed." + ("  Part A is done!" if passed == len(results) else ""))
    return 0 if passed == len(results) else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check a Flet project before you build it.")
    parser.add_argument("project", nargs="?", type=Path, help="the project folder (with pyproject.toml)")
    parser.add_argument("--bump", choices=["major", "minor", "patch"], help="next version, and build number + 1")
    parser.add_argument("--test", action="store_true", help="run the Part A self-test")
    args = parser.parse_args(argv)
    if args.test:
        return _test()
    if not args.project:
        parser.error("give a project folder, or --test")
    if args.bump:
        return bump(args.project, args.bump)
    return report(args.project)


if __name__ == "__main__":
    sys.exit(main())
