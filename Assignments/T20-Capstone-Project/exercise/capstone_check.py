"""
capstone_check.py - how far along is your capstone? (Module 20)
================================================================
Looks at a project folder and reports, for each capstone requirement,
what it can check without a person:

    PASS  done
    WARN  probably fine, but look (the checker can't be sure)
    FAIL  missing or wrong

    python capstone_check.py starter              # your project folder
    python capstone_check.py starter --no-tests   # skip running pytest (faster)
    python capstone_check.py ../examples/recall   # the reference: should pass

It exits with 1 if anything FAILs, so you can run it before every commit.

What it can't check is most of the grade: whether the app solves a real
problem, works well, looks good and is easy to use. A project that passes
every line here has the parts; the demo shows whether they work.

Reads only; changes nothing (pytest runs with its cache turned off).
Needs Python 3.10+ (on 3.10: pip install tomli).
"""

from __future__ import annotations

import argparse
import ast
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    import tomllib                                    # Python 3.11+
except ModuleNotFoundError:                           # pragma: no cover
    try:
        import tomli as tomllib                       # Python 3.10: pip install tomli
    except ModuleNotFoundError:
        tomllib = None

MIN_TESTS = 25
MIN_SCREEN_TESTS = 3
MIN_ROUTES = 4
MIN_SCREENSHOTS = 4
PLACEHOLDER_ORGS = {"edu.example", "com.example", "com.mycompany", "com.flet"}
LAYERS = ["models", "errors", "repository", "service", "state", "ui"]
STORAGE_NAME = re.compile(r"repositor|storage|database|migration|(^|_)db(_|$)", re.I)
SQL = re.compile(r"\b(SELECT\s.+\sFROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+TABLE)\b",
                 re.I | re.S)
NETWORK_AND_SQL = {"sqlite3", "httpx", "requests", "aiohttp", "urllib.request", "socket", "websockets"}
SKIP_DIRS = {"build", "dist", ".venv", "venv", "__pycache__", ".flet", ".pytest_cache",
             ".git", "node_modules", "site-packages"}
SECRETS = ("*.jks", "*.keystore", "keystore.properties", "key.properties", ".env")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


# ---------------------------------------------------------------- the report

@dataclass
class Report:
    lines: list[tuple[str, str, str]] = field(default_factory=list)   # (section, mark, text)
    section: str = ""

    def start(self, title: str):
        self.section = title

    def add(self, mark: str, text: str):
        self.lines.append((self.section, mark, text))

    def check(self, ok: bool, good: str, bad: str, mark_if_bad: str = "FAIL"):
        self.add("PASS" if ok else mark_if_bad, good if ok else bad)
        return ok

    def count(self, mark: str) -> int:
        return sum(1 for _, m, _ in self.lines if m == mark)

    def print(self, colour: bool):
        paint = {"PASS": "32", "WARN": "33", "FAIL": "31"}
        last = None
        for section, mark, text in self.lines:
            if section != last:
                print(f"\n{section}")
                last = section
            shown = f"\033[{paint[mark]}m{mark}\033[0m" if colour else mark
            print(f"  {shown}  {text}")
        print(f"\n{self.count('PASS')} PASS, {self.count('WARN')} WARN, {self.count('FAIL')} FAIL")


# ---------------------------------------------------------------- helpers

def python_files(folder: Path) -> list[Path]:
    found = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        found += [Path(root, f) for f in files if f.endswith(".py")]
    return sorted(found)


def parse(path: Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return None


def imports(tree: ast.Module) -> set[str]:
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module)
    return names


def png_size(path: Path) -> tuple[int, int] | None:
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def relative(path: Path, project: Path) -> str:
    return str(path.relative_to(project))


def find_package(src: Path) -> Path | None:
    """The folder under src/ that holds the app's layers (recall/, app/...)."""
    best, score = None, 0
    for d in sorted(p for p in src.iterdir() if p.is_dir() and p.name not in SKIP_DIRS):
        here = sum(1 for name in LAYERS if (d / f"{name}.py").exists() or (d / name).is_dir())
        if here > score:
            best, score = d, here
    return best


def text_of(files: list[Path]) -> str:
    return "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files)


# ---------------------------------------------------------------- the checks

def check_pyproject(project: Path, report: Report) -> dict:
    report.start("R9  Release: pyproject.toml")
    path = project / "pyproject.toml"
    if not report.check(path.exists(), "pyproject.toml", "no pyproject.toml (Module 19)"):
        return {}
    if tomllib is None:
        report.add("FAIL", "can't read TOML on this Python: pip install tomli")
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        report.add("FAIL", f"pyproject.toml isn't valid TOML: {e}")
        return {}

    proj, flet = data.get("project", {}), data.get("tool", {}).get("flet", {})
    name, version = proj.get("name", ""), str(proj.get("version", ""))
    report.check(bool(re.fullmatch(r"[a-z][a-z0-9-]*", name)),
                 f"name {name!r}", f"name {name!r}: lowercase letters, digits and -")
    if report.check(bool(SEMVER.match(version)), f"version {version}",
                    f"version {version!r} isn't MAJOR.MINOR.PATCH"):
        if version.startswith("0."):
            report.add("WARN", f"version {version}: the version you submit should be 1.0.0 or more")
    description = proj.get("description", "")
    report.check(bool(description) and "TODO" not in description,
                 "description", "description is missing or still TODO")
    deps = proj.get("dependencies", [])
    report.check(any(re.match(r"flet\s*==", d) for d in deps),
                 "flet pinned (flet==...)", "dependencies don't pin flet (flet==1.1.4)")
    if any("TODO" in d for d in deps):
        report.add("FAIL", "dependencies still have a TODO")

    org = flet.get("org", "")
    if not org:
        report.add("FAIL", "[tool.flet] org is missing")
    elif org in PLACEHOLDER_ORGS:
        report.add("WARN", f"org {org!r} is a placeholder: use edu.<school>.<you> (your bundle id)")
    else:
        report.add("PASS", f"org {org!r}: bundle id {org}.{name.replace('-', '_')}")
    for key in ("product", "company", "copyright"):
        value = str(flet.get(key, ""))
        report.check(bool(value) and "TODO" not in value, f"{key} {value!r}",
                     f"[tool.flet] {key} is missing or still TODO")
    build = flet.get("build_number")
    report.check(isinstance(build, int) and build >= 1, f"build_number {build}",
                 "[tool.flet] build_number missing (an integer, +1 for every build)")
    app_path = flet.get("app", {}).get("path", "")
    src = project / app_path if app_path else project
    report.check(bool(app_path) and (src / "main.py").exists(),
                 f"app path {app_path!r} has main.py", "[tool.flet.app] path doesn't point at main.py")
    report.check("splash" in flet, "splash colours", "no [tool.flet.splash] colours", "WARN")
    return {"name": name, "version": version, "src": src if (src / "main.py").exists() else None,
            "product": flet.get("product", "")}


def check_assets(src: Path, report: Report):
    report.start("R9  Release: icon and splash")
    icon = src / "assets" / "icon.png"
    svg = src / "assets" / "icon.svg"
    if svg.exists():
        report.add("PASS", "assets/icon.svg")
    elif report.check(icon.exists(), "assets/icon.png",
                      "no assets/icon.png (tools/make_icon.py draws one)"):
        size = png_size(icon)
        report.check(bool(size) and size[0] == size[1] and size[0] >= 1024,
                     f"icon {size[0]}x{size[1]}" if size else "",
                     f"icon is {size}: it should be square, at least 1024x1024" if size else "icon.png isn't a PNG")
    report.check((src / "assets" / "splash.png").exists(), "assets/splash.png",
                 "no assets/splash.png (the build uses the icon)", "WARN")


def check_layers(src: Path, report: Report) -> Path | None:
    report.start("R5  Layers (Module 15)")
    package = find_package(src)
    if not report.check(package is not None, f"package src/{package.name if package else ''}/",
                        "no package under src/ with the layers"):
        return None
    for name in LAYERS:
        report.check((package / f"{name}.py").exists() or (package / name).is_dir(),
                     f"{name}", f"no {name}.py (or {name}/)")

    # The screens and the view model never touch storage or the network.
    top = [package / "state.py"] + python_files(package / "ui") + ([package / "ui.py"] if (package / "ui.py").exists() else [])
    clean = True
    for path in [p for p in top if p.exists()]:
        tree = parse(path)
        bad = sorted(imports(tree) & NETWORK_AND_SQL) if tree else []
        if bad:
            clean = False
            report.add("FAIL", f"{relative(path, src)} imports {', '.join(bad)}: only the lower layers may")
    if clean:
        report.add("PASS", "ui/ and state.py don't import sqlite3 or a network library")

    service = package / "service.py"
    if service.exists() and (tree := parse(service)):
        report.check("flet" not in {n.split(".")[0] for n in imports(tree)},
                     "service.py doesn't import flet (the rules work without a screen)",
                     "service.py imports flet: keep the rules free of the UI", "WARN")

    # Every SQL statement lives in a storage file.
    stray = []
    for path in python_files(src):
        if STORAGE_NAME.search(path.stem) or (tree := parse(path)) is None:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and SQL.search(node.value):
                stray.append(f"{relative(path, src)}:{node.lineno}")
    report.check(not stray, "SQL only in the repository files",
                 f"SQL outside the repository: {', '.join(stray[:5])}")
    return package


def check_screens(package: Path, report: Report):
    report.start("R2  Screens and routing (Module 9)")
    routes, nested = 0, False
    for path in python_files(package):
        tree = parse(path)
        for node in ast.walk(tree) if tree else []:
            if isinstance(node, ast.Call):
                func = node.func
                called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                if called == "Route":
                    routes += 1
                    nested = nested or any(k.arg == "children" for k in node.keywords)
    report.check(routes >= MIN_ROUTES, f"{routes} routes (ft.Route)",
                 f"{routes} routes: at least {MIN_ROUTES} screens, each an ft.Route")
    report.check(nested, "nested routes (the back arrow goes one level up)",
                 "no nested routes (children=[...])", "WARN")


def check_features(package: Path, report: Report):
    source = text_of(python_files(package))

    report.start("R3  Forms, validation, confirmation (Modules 6, 11)")
    report.check("ValidationError" in source, "ValidationError: the rules refuse bad input",
                 "no ValidationError: where are bad values refused?", "WARN")
    report.check(re.search(r"\berror\s*=", source) is not None, "errors shown under fields (error=)",
                 "no field shows an error (TextField(error=...))", "WARN")
    report.check(re.search(r"AlertDialog|confirm", source) is not None, "a confirmation before deleting",
                 "no confirmation dialog found", "WARN")

    report.start("R6  Loading, empty and error states")
    report.check(re.search(r"ProgressRing|ProgressBar", source) is not None, "a progress indicator",
                 "no ProgressRing/ProgressBar: what shows while something loads?", "WARN")
    report.check(re.search(r"empty", source, re.I) is not None, "an empty state",
                 "nothing called 'empty': what does an empty list show?", "WARN")

    report.start("R7  Responsive, light and dark (Modules 7, 8)")
    report.check(re.search(r"ResponsiveRow|\bcol\s*=|on_resize|page\.width|max_width|MAX_WIDTH", source) is not None,
                 "adapts to the window width", "nothing adapts to the width (ResponsiveRow, col=, on_resize)", "WARN")
    report.check(re.search(r"ThemeMode|dark_theme", source) is not None, "light/dark theme",
                 "no ThemeMode or dark_theme: try it in dark mode", "WARN")


def check_storage(package: Path, report: Report):
    report.start("R4  Persistence (Module 14)")
    files = [(p, parse(p)) for p in python_files(package)]
    sqlite_files = [p for p, t in files if t and "sqlite3" in imports(t)]
    if not report.check(bool(sqlite_files), f"SQLite in {', '.join(p.name for p in sqlite_files)}",
                        "nothing imports sqlite3"):
        return
    source = text_of(sqlite_files)
    report.check("MIGRATIONS" in source and "user_version" in source,
                 "MIGRATIONS + PRAGMA user_version", "no MIGRATIONS list with PRAGMA user_version")
    report.check("Protocol" in text_of([package / "repository.py"]) if (package / "repository.py").exists() else False,
                 "a Repository Protocol (storage can be swapped in tests)",
                 "no Protocol in repository.py", "WARN")


def check_tests(project: Path, run: bool, report: Report):
    report.start("R8  Tests (Module 18)")
    tests = project / "tests"
    if not report.check(tests.is_dir(), "tests/", "no tests/ folder"):
        return
    screen_tests = 0
    for path in python_files(tests):
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.name.startswith("test_") and "AppTester" in text:
            screen_tests += len(re.findall(r"^\s*(?:async\s+)?def test_", text, re.M))
    report.check(screen_tests >= MIN_SCREEN_TESTS, f"{screen_tests} screen tests with AppTester",
                 f"{screen_tests} screen tests with AppTester: at least {MIN_SCREEN_TESTS}")
    if not run:
        report.add("WARN", "pytest not run (--no-tests)")
        return
    try:
        done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                              cwd=project, capture_output=True, text=True, timeout=600,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
        report.add("FAIL", "pytest took more than 10 minutes")
        return
    summary = (done.stdout.strip().splitlines() or [""])[-1]
    counts = {kind: int(n) for n, kind in re.findall(r"(\d+) (passed|failed|errors?|skipped)", summary)}
    passed = counts.get("passed", 0)
    broken = counts.get("failed", 0) + counts.get("error", 0) + counts.get("errors", 0)
    if done.returncode not in (0, 1) and not counts:
        report.add("FAIL", f"pytest couldn't run: {(done.stderr or done.stdout).strip().splitlines()[-1:]}")
        return
    report.check(broken == 0, f"pytest: {summary}", f"pytest: {summary}")
    report.check(passed >= MIN_TESTS, f"{passed} tests pass (at least {MIN_TESTS})",
                 f"{passed} tests pass: at least {MIN_TESTS}")


def check_release(src: Path, report: Report):
    report.start("R9  Release: log and About (Module 19)")
    main = (src / "main.py").read_text(encoding="utf-8")
    report.check((src / "release.py").exists() or "RotatingFileHandler" in main,
                 "a log file (release.py)", "no release.py / log file")
    report.check("setup_logging" in main or "RotatingFileHandler" in main,
                 "main.py starts the log", "main.py doesn't start a log file")
    report.check("AboutButton" in main or "About" in main, "an About sheet",
                 "no About sheet (version, build, log)")
    report.check("cannot_start" in main or "except" in main, "a screen for when it can't start",
                 "main.py doesn't handle a failed start", "WARN")


def check_docs(project: Path, info: dict, report: Report):
    report.start("R10 Documents and screenshots")
    for name in ("README.md", "CHANGELOG.md", "docs/proposal.md", "docs/design.md", "docs/test-plan.md"):
        path = project / name
        if not path.exists():
            report.add("FAIL", f"no {name}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        todos = text.count("TODO")
        words = len(text.split())
        if todos:
            report.add("FAIL", f"{name}: {todos} TODO left")
        elif words < 80:
            report.add("WARN", f"{name}: only {words} words")
        else:
            report.add("PASS", f"{name} ({words} words)")
    changelog = project / "CHANGELOG.md"
    if changelog.exists() and info.get("version"):
        report.check(info["version"] in changelog.read_text(encoding="utf-8"),
                     f"CHANGELOG has {info['version']}",
                     f"CHANGELOG doesn't mention version {info['version']}", "WARN")
    shots = [p for p in (project / "screenshots").glob("*")
             if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp")] if (project / "screenshots").is_dir() else []
    report.check(len(shots) >= MIN_SCREENSHOTS, f"{len(shots)} screenshots",
                 f"{len(shots)} screenshots in screenshots/: at least {MIN_SCREENSHOTS}")


def check_secrets(project: Path, report: Report):
    report.start("Safety: no secrets in what you submit")
    ignore = project / ".gitignore"
    listed = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    missing = [s for s in ("*.jks", "*.keystore", ".env") if s not in listed]
    report.check(not missing, ".gitignore keeps keystores and .env out",
                 f".gitignore doesn't list {', '.join(missing)}")
    found = []
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found += [relative(Path(root, f), project) for f in files
                  if any(Path(f).match(pattern) for pattern in SECRETS)]
    report.check(not found, "no keystore or .env files in the folder",
                 f"{', '.join(found)}: keep these out of what you hand in", "WARN")


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a capstone project folder.")
    parser.add_argument("project", nargs="?", default=".", help="the project folder (has pyproject.toml)")
    parser.add_argument("--no-tests", action="store_true", help="don't run pytest")
    args = parser.parse_args(argv)
    project = Path(args.project).resolve()
    if not project.is_dir():
        print(f"{project} isn't a folder")
        return 2

    report = Report()
    info = check_pyproject(project, report)
    src = info.get("src") or (project / "src" if (project / "src" / "main.py").exists() else None)
    if src:
        check_assets(src, report)
        package = check_layers(src, report)
        if package:
            check_screens(package, report)
            check_storage(package, report)
            check_features(package, report)
        check_release(src, report)
    else:
        report.start("R5  Layers")
        report.add("FAIL", "no src/main.py: nothing else can be checked")
    check_tests(project, not args.no_tests, report)
    check_docs(project, info, report)
    check_secrets(project, report)

    title = f"{info.get('product') or project.name} {info.get('version', '')}".strip()
    print(f"Capstone check: {title}  ({project})")
    report.print(colour=sys.stdout.isatty() and not os.environ.get("NO_COLOR"))
    print("R1 (a real problem) and the demo are checked by a person.")
    return 1 if report.count("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
