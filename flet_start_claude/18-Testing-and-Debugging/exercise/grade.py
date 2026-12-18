"""
grade.py - checks your Module 18 exercise
=========================================
    python grade.py                (from the exercise folder; takes about 20 seconds)

It never changes your files: every step runs in a temporary copy.

  Step 1  Your tests pass on the real code.
  Step 2  Your tests catch broken rules. The grader makes 12 copies of the
          gym package, each with ONE rule quietly broken (a "mutant": a `<`
          turned into `<=`, 7 days turned into 8...), and runs your tests on
          each. A mutant your tests still pass on has "survived": no test
          looks at that rule closely enough. Catch at least 10.
  Step 3  Your screen tests catch the 3 reported bugs: on the ORIGINAL
          gym_app.py (kept inside this file), at least 3 of your tests in
          tests/test_gym_app.py must fail.
  Step 4  The 3 bugs are fixed: the grader's own screen checks, on your gym_app.py.
  Info    Coverage of gym/service.py, if `coverage` is installed.
"""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEED_CAUGHT = 10
NEED_BUG_FAILURES = 3

PYTEST_INI = """[pytest]
pythonpath = .
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
"""

# (what's broken, file, original text, broken text)
MUTANTS = [
    ("booking opens 8 days before, not 7", "gym/service.py",
     "BOOKING_OPENS = timedelta(days=7)", "BOOKING_OPENS = timedelta(days=8)"),
    ("a class can be booked at the exact moment it starts", "gym/service.py",
     "        if now >= gym_class.starts:\n            raise BookingClosed",
     "        if now > gym_class.starts:\n            raise BookingClosed"),
    ("names are compared with case ('ana' isn't 'Ana')", "gym/models.py",
     "return a.strip().casefold() == b.strip().casefold()", "return a.strip() == b.strip()"),
    ("one person more than the capacity gets a place", "gym/service.py",
     "if len(self.roster(class_id)) < gym_class.capacity:", "if len(self.roster(class_id)) <= gym_class.capacity:"),
    ("waitlist places count towards the limit of 3", "gym/service.py",
     "for b in self._repo.bookings_of(member) if not b.waitlisted}", "for b in self._repo.bookings_of(member)}"),
    ("the limit is 4 classes, not 3", "gym/service.py",
     "if len(self.upcoming(member)) >= MAX_UPCOMING:", "if len(self.upcoming(member)) > MAX_UPCOMING:"),
    ("the LAST person to join the waitlist moves up", "gym/service.py",
     "promoted = replace(waiting[0], waitlisted=False)", "promoted = replace(waiting[-1], waitlisted=False)"),
    ("nobody moves up from the waitlist", "gym/service.py",
     "        if not waiting:\n            return None", "        if True:\n            return None"),
    ("cancelling exactly 2 hours before is refused", "gym/service.py",
     "if not booking.waitlisted and now > deadline:", "if not booking.waitlisted and now >= deadline:"),
    ("waitlist positions start at 0", "gym/service.py",
     "                return i + 1", "                return i"),
    ("classes that have started still count towards the limit", "gym/service.py",
     "if c.starts > now and c.id in ids]", "if c.id in ids]"),
    ("leaving the waitlist is refused after the cancel deadline", "gym/service.py",
     "if not booking.waitlisted and now > deadline:", "if now > deadline:"),
]

HIDDEN_CHECKS = '''
from datetime import datetime
import pytest
from apptest import AppTester
from gym_app import GymApp, build_service

NOW = datetime(2026, 12, 18, 9, 0)


@pytest.fixture
async def app():
    async with AppTester.start(component=GymApp, args=(build_service(lambda: NOW),)) as tester:
        yield tester


async def test_booking_still_works(app):
    await app.tap(text="Book", within=app.find(key="class-yoga"))
    assert app.exists(text="You're booked", within=app.find(key="class-yoga"))
    assert "Yoga" in (app.snack or "")


async def test_B1_cancelling_redraws_the_card(app):
    await app.tap(text="Book", within=app.find(key="class-yoga"))
    await app.tap(text="Cancel", within=app.find(key="class-yoga"))
    card = app.find(key="class-yoga")
    assert not app.exists(text="You're booked", within=card), "the card still says You're booked"
    assert app.exists(text="4 of 10 spots left", within=card), "the spots didn't come back"


async def test_B2_a_waitlist_place_isnt_called_booked(app):
    await app.tap(text="Join waitlist", within=app.find(key="class-hiit"))
    snack = (app.snack or "").lower()
    assert "waitlist" in snack and not snack.startswith("booked"), f"the SnackBar said {app.snack!r}"
    assert "2" in snack, "say which place in the queue: #2"


async def test_B3_a_started_class_doesnt_crash(app):
    card = app.find(key="class-spin")
    books = [b for b in app.find_all(text="Book", within=card) if not getattr(b, "disabled", False)]
    if books:                                  # still offered: then it must explain, not crash
        await app.tap(control=books[0])
        assert "started" in (app.snack or "").lower(), f"the SnackBar said {app.snack!r}"


async def test_B3_a_class_not_open_yet_explains(app):
    await app.tap(text="Book", within=app.find(key="class-boxing"))
    assert (app.snack or "").startswith("Booking opens"), f"the SnackBar said {app.snack!r}"


async def test_B3_no_name_explains(app):
    await app.enter_text("", label="Your name")
    books = [b for b in app.find_all(text="Book", within=app.find(key="class-yoga"))
             if not getattr(b, "disabled", False)]
    if books:
        await app.tap(control=books[0])
        assert app.snack, "say what's wrong"
'''

# The original gym_app.py, with its three bugs, so step 3 can run your screen tests on it.
ORIGINAL_APP = (
    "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"
)


# --- running pytest in a copy ------------------------------------------------------------

def make_copy(into: Path) -> Path:
    work = into / "work"
    shutil.copytree(HERE, work, ignore=shutil.ignore_patterns(
        "__pycache__", ".pytest_cache", ".coverage", "htmlcov", ".flet", "*.pyc"))
    (work / "grade_pytest.ini").write_text(PYTEST_INI)
    return work


def run_pytest(work: Path, *targets: str, extra=(), timeout=120) -> tuple[int, int, str]:
    """Run pytest in `work`. Returns (passed, failed_or_errors, output)."""
    report = work / "report.xml"
    report.unlink(missing_ok=True)
    cmd = [sys.executable, "-m", "pytest", "-c", "grade_pytest.ini", "-q", "-p", "no:cacheprovider",
           f"--junitxml={report}", *extra, *targets]
    env = {k: v for k, v in os.environ.items() if k != "PYTEST_ADDOPTS"}
    env["COLUMNS"] = "200"                     # so pytest's one-line summaries aren't cut short
    try:
        done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 0, 1, "(timed out)"
    output = done.stdout + done.stderr
    if not report.exists():
        return 0, 1, output
    suite = ET.parse(report).getroot()
    suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
    total = int(suite.get("tests", 0))
    bad = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
    skipped = int(suite.get("skipped", 0))
    return total - bad - skipped, bad, output


def line(step: str, result: str, ok: bool | None) -> None:
    mark = {True: "OK", False: "NOT YET", None: ""}[ok]
    print(f"  {step:<52} {result:<22} {mark}")


# --- the steps ---------------------------------------------------------------------------

def main() -> int:
    if not (HERE / "tests").is_dir() or not (HERE / "gym" / "service.py").is_file():
        print("Run this from the exercise folder (it needs gym/ and tests/).")
        return 2
    print("Module 18 exercise: Gym class bookings\n")
    ok_all = True

    with tempfile.TemporaryDirectory() as tmp:
        work = make_copy(Path(tmp))

        # Step 1
        passed, bad, output = run_pytest(work, "tests")
        step1 = bad == 0 and passed > 0
        line("Step 1  your tests pass on the real code", f"{passed} passed, {bad} failed", step1)
        if not step1:
            print("\n" + output[-3000:])
            print("Fix your tests first: the gym package is right, so a failing test is a wrong test.")
            return 1

        # Step 2
        survivors = []
        for what, rel, old, new in MUTANTS:
            target = work / rel
            source = target.read_text()
            if source.count(old) != 1:
                print(f"\n  (grader problem: couldn't break '{what}': was {rel} changed?)")
                survivors.append(what)
                continue
            target.write_text(source.replace(old, new))
            _, bad, _ = run_pytest(work, "tests", extra=["-x"])
            target.write_text(source)
            if bad == 0:
                survivors.append(what)
        caught = len(MUTANTS) - len(survivors)
        step2 = caught >= NEED_CAUGHT
        ok_all &= step2
        line("Step 2  broken rules your tests caught", f"{caught} of {len(MUTANTS)} (need {NEED_CAUGHT})", step2)
        for what in survivors:
            print(f"          survived: {what}")

        # Step 3
        app_tests = work / "tests" / "test_gym_app.py"
        if app_tests.exists():
            mine = (work / "gym_app.py").read_text()
            (work / "gym_app.py").write_text(zlib.decompress(base64.b64decode(ORIGINAL_APP)).decode())
            _, bad, _ = run_pytest(work, "tests/test_gym_app.py")
            (work / "gym_app.py").write_text(mine)
        else:
            bad = 0
        step3 = bad >= NEED_BUG_FAILURES
        ok_all &= step3
        line("Step 3  your screen tests fail on the buggy app", f"{bad} failed (need {NEED_BUG_FAILURES})", step3)

        # Step 4
        hidden = work / "grader_checks"
        hidden.mkdir()
        (hidden / "test_hidden.py").write_text(HIDDEN_CHECKS)
        passed, bad, output = run_pytest(work, "grader_checks", extra=["--tb=no", "-rf"])
        step4 = bad == 0 and passed > 0
        ok_all &= step4
        line("Step 4  the 3 reported bugs are fixed", f"{passed} of {passed + bad} checks", step4)
        if not step4:
            for row in output.splitlines():
                if row.startswith("FAILED"):
                    name, _, why = row.removeprefix("FAILED grader_checks/test_hidden.py::test_").partition(" - ")
                    print(f"          {name}: {why[:110]}")

        # Info: coverage
        try:
            import coverage  # noqa: F401
        except ImportError:
            line("Info    coverage of gym/service.py", "(pip install coverage)", None)
        else:
            subprocess.run([sys.executable, "-m", "coverage", "run", "--branch", "--source=gym", "-m", "pytest",
                            "-c", "grade_pytest.ini", "-q", "-p", "no:cacheprovider", "tests"],
                           cwd=work, capture_output=True, text=True)
            done = subprocess.run([sys.executable, "-m", "coverage", "report", "--include=gym/service.py"],
                                  cwd=work, capture_output=True, text=True)
            total = [r for r in done.stdout.splitlines() if r.startswith("gym/service.py")]
            line("Info    coverage of gym/service.py", total[0].split()[-1] if total else "?", None)

    print()
    print("All done. Well tested!" if ok_all else "Not finished yet: see the NOT YET lines above.")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
