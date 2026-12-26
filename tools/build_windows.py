"""Builds the Windows program and its installer (ADR 0044), into `dist/`. Runs only on Windows.

    python tools/build_windows.py

Needs Inno Setup 6 (https://jrsoftware.org/isinfo.php).
"""

import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import urllib.request
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

from chat_beast import __version__

ROOT = Path(__file__).parents[1]
SOURCES = ROOT / "packaging" / "windows"
DIST = ROOT / "dist"
NAME = "ChatBeast"
LICENSE_FILE = re.compile(r"(licen[cs]e|copying|notice|authors)", re.IGNORECASE)

VERSION_INFO = """\
VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
  kids=[
    StringFileInfo([StringTable("040904B0", [
      StringStruct("FileDescription", "Chat Beast"),
      StringStruct("ProductName", "Chat Beast"),
      StringStruct("FileVersion", "{version}"),
      StringStruct("ProductVersion", "{version}"),
      StringStruct("OriginalFilename", "{name}.exe"),
    ])]),
    VarFileInfo([VarStruct("Translation", [1033, 1200])]),
  ],
)
"""
"""What Windows shows about the exe, such as its name in the Task Manager."""


def main() -> int:
    if sys.platform != "win32":
        print("The Windows version can only be built on Windows.", file=sys.stderr)
        return 1
    program = build_program()
    try_program(program)
    (program / "Licenses.txt").write_text(licenses(), encoding="utf-8")
    print(f"Built {build_installer(program)}")
    return 0


def build_program() -> Path:
    """Build the folder with the exe and everything it needs."""
    work = DIST / "work"
    work.mkdir(parents=True, exist_ok=True)
    numbers = (*(int(number) for number in __version__.split(".")), 0)
    version_file = work / "version.txt"
    version_file.write_text(
        VERSION_INFO.format(numbers=numbers, version=__version__, name=NAME), encoding="utf-8"
    )
    command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed"]
    command += ["--name", NAME, "--icon", str(ROOT / "src" / "chat_beast" / "icon.ico")]
    command += ["--version-file", str(version_file)]
    command += ["--distpath", str(DIST), "--workpath", str(work), "--specpath", str(work)]
    command += ["--collect-data", "chat_beast", "--collect-data", "nicegui"]
    command += ["--copy-metadata", "nicegui", "--exclude-module", "tkinter"]
    subprocess.run([*command, str(SOURCES / "start.py")], check=True)
    return DIST / NAME


def try_program(program: Path) -> None:
    """Check that the built program starts, since a missing part only shows then."""
    port = "8499"
    with tempfile.TemporaryDirectory(prefix="chat-beast-") as folder:
        command = [str(program / f"{NAME}.exe"), "--no-browser", "--folder", folder, "--port", port]
        process = subprocess.Popen(command)
        try:
            for page in ("admin/", "beast"):
                _wait_for(f"http://127.0.0.1:{port}/{page}", process)
        finally:
            process.kill()
            process.wait()
    print("The built program starts")


def _wait_for(address: str, process: subprocess.Popen[bytes]) -> None:
    for _ in range(60):
        if process.poll() is not None:
            raise SystemExit(f"The built program stopped (exit code {process.returncode}).")
        try:
            with urllib.request.urlopen(address, timeout=5):
                return
        except OSError:
            time.sleep(0.5)
    raise SystemExit(f"The built program doesn't answer at {address}.")


def build_installer(program: Path) -> Path:
    compiler = _inno_setup()
    options = [f"/DVersion={__version__}", f"/DProgram={program}", f"/O{DIST}", "/Qp"]
    subprocess.run([compiler, *options, str(SOURCES / "installer.iss")], check=True)
    return DIST / f"{NAME}Setup-{__version__}.exe"


def _inno_setup() -> str:
    folders = [os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES")]
    folders.append(str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs"))
    places = [str(Path(folder) / "Inno Setup 6") for folder in folders if folder]
    found = shutil.which("ISCC", path=os.pathsep.join([*places, os.environ["PATH"]]))
    if found is None:
        raise SystemExit("Inno Setup 6 isn't installed: https://jrsoftware.org/isinfo.php")
    return found


def licenses() -> str:
    """The licenses of everything the program contains, which they require to be passed on."""
    texts = ["Chat Beast\n\n" + (ROOT / "LICENSE").read_text(encoding="utf-8")]
    python = Path(sysconfig.get_path("stdlib")).parent / "LICENSE_PYTHON.txt"
    if python.is_file():
        texts.append("Python\n\n" + python.read_text(encoding="utf-8"))
    for name in sorted(_libraries("chat-beast"), key=str.lower):
        library = metadata.distribution(name)
        about = library.metadata
        kind = about.get("License-Expression") or about.get("License") or "see below"
        text = f"{about['Name']} {library.version} ({kind.splitlines()[0]})\n"
        text += about.get("Home-page") or ""
        for file in library.files or []:
            if LICENSE_FILE.search(file.name) and file.suffix not in {".py", ".pyc"}:
                path = Path(str(file.locate()))
                if path.is_file():
                    text += "\n\n" + path.read_text(encoding="utf-8", errors="replace")
        texts.append(text)
    return f"\n\n{'=' * 80}\n\n".join(texts)


def _libraries(package: str) -> set[str]:
    """Everything a package needs, directly or not."""
    found: set[str] = set()
    waiting = [Requirement(package)]
    seen = set()
    while waiting:
        package_needed = waiting.pop()
        for line in metadata.requires(package_needed.name) or []:
            needed = Requirement(line)
            extras = package_needed.extras or {""}
            if needed.marker and not any(needed.marker.evaluate({"extra": e}) for e in extras):
                continue
            try:
                name = metadata.distribution(needed.name).metadata["Name"]
            except metadata.PackageNotFoundError:
                continue
            if (name, *needed.extras) not in seen:
                seen.add((name, *needed.extras))
                found.add(name)
                waiting.append(needed)
    return found


if __name__ == "__main__":
    sys.exit(main())
