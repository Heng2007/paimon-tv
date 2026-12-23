"""Make the app that runs without Python: dist/Paimon-TV-<version>.zip.

    py -3.11 package/build.py

It is the same code as "Paimon TV.bat" starts, with Python and the packages of
requirements.txt beside it. See "The two versions" in docs/HANDOFF.md.
"""
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD, DIST = ROOT / "build", ROOT / "dist"  # neither is in git
APP = DIST / "Paimon TV"
TOOLS = ["pyinstaller==6.22.3", "pyinstaller-hooks-contrib==2026.11"]
# They only help to build, so their licences stay out. PyInstaller's own part is in the app.
NOT_IN_APP = {"pip", "setuptools", "packaging", "altgraph", "pefile", "pywin32_ctypes",
              "pyinstaller_hooks_contrib"}
VERSION = re.search(r'__version__ = "(.+)"', (ROOT / "paimon/__init__.py").read_text("utf-8"))[1]
# .NET refuses files that Windows marked as downloaded, which is what an unpacked zip has.
ALLOW_DOWNLOADED = """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <runtime>
    <loadFromRemoteSources enabled="true"/>
  </runtime>
</configuration>
"""


def run(*command):
    subprocess.run([str(part) for part in command], check=True, cwd=ROOT)


def copy_licences(packages):
    """Python, and every package that is in the app, asks for its licence to go with it."""
    folder = APP / "licenses"
    shutil.copytree(ROOT / "package" / "licenses", folder)  # of files that come without theirs
    shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", folder / "Python.txt")
    for info in packages.glob("*.dist-info"):
        name = info.name.split("-")[0]
        if name in NOT_IN_APP:
            continue
        for number, licence in enumerate(sorted(
                file for file in info.rglob("*") if re.match("licen[cs]e|copying|notice", file.name, re.I)
                and file.is_file())):
            shutil.copy(licence, folder / f"{name}{f'-{number + 1}' if number else ''}.txt")


def main():
    if sys.version_info[:2] != (3, 11):
        sys.exit("Use Python 3.11, like the app: py -3.11 package/build.py")
    packages = BUILD / "venv"
    if not packages.exists():
        venv.create(packages, with_pip=True)
    python = packages / "Scripts" / "python.exe"
    run(python, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", "requirements.txt", *TOOLS)
    shutil.rmtree(APP, ignore_errors=True)
    run(python, "-m", "PyInstaller", "package/app.spec", "--noconfirm", "--log-level", "WARN",
        "--distpath", DIST, "--workpath", BUILD / "work")
    (APP / "Paimon TV.exe.config").write_text(ALLOW_DOWNLOADED, "utf-8")
    shutil.copy(ROOT / "LICENSE", APP / "LICENSE.txt")
    copy_licences(packages / "Lib" / "site-packages")
    zipped = shutil.make_archive(str(DIST / f"Paimon-TV-{VERSION}"), "zip", DIST, APP.name)
    print(zipped, f"{Path(zipped).stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
