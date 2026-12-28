"""What the installed program needs from Windows (ADR 0046). Kept small, as it only runs there."""

import ctypes
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

NAME = "Chat Beast"
ICON = Path(__file__).with_name("icon.ico")
MUTEX = "ChatBeastIsRunning"
"""The installer also looks for this name, so that it doesn't replace a running program."""
REGISTRY_KEY = r"Software\Chat Beast"
FOLDER_VALUE = "Folder"
"""The installer writes the chosen folder here (ADR 0045)."""
PORT_VALUE = "Port"
"""The port of the running program, for when it's started again."""


def chosen_folder() -> Path | None:
    """The folder chosen in the installer, or None if it wasn't installed."""
    if sys.platform != "win32":
        raise NotImplementedError
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            return Path(str(winreg.QueryValueEx(key, FOLDER_VALUE)[0]))
    except FileNotFoundError:
        return None


def remember_folder(folder: Path) -> None:
    """Change the chosen folder."""
    if sys.platform != "win32":
        raise NotImplementedError
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
        winreg.SetValueEx(key, FOLDER_VALUE, 0, winreg.REG_SZ, str(folder))


def last_port() -> int | None:
    """The port that was used last, or None if it never ran."""
    if sys.platform != "win32":
        raise NotImplementedError
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            return int(winreg.QueryValueEx(key, PORT_VALUE)[0])
    except FileNotFoundError:
        return None


def remember_port(port: int) -> None:
    if sys.platform != "win32":
        raise NotImplementedError
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
        winreg.SetValueEx(key, PORT_VALUE, 0, winreg.REG_DWORD, port)


def is_first() -> bool:
    """Whether no other installed Chat Beast is running for this user. Call it only once."""
    if sys.platform != "win32":
        raise NotImplementedError
    already_exists = 183
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    # It's never closed: Windows does that when the program ends, however it ends.
    kernel32.CreateMutexW(None, False, MUTEX)
    return ctypes.get_last_error() != already_exists


def show_error(message: str) -> None:
    """Show a message and wait until it's closed."""
    if sys.platform != "win32":
        raise NotImplementedError
    error_icon, in_front = 0x10, 0x10000
    ctypes.windll.user32.MessageBoxW(None, message, NAME, error_icon | in_front)


def ask(question: str) -> bool:
    """Show a question and wait for Yes or No."""
    if sys.platform != "win32":
        raise NotImplementedError
    yes_or_no, warning_icon, no_is_default, in_front, yes = 0x4, 0x30, 0x100, 0x10000, 6
    style = yes_or_no | warning_icon | no_is_default | in_front
    return bool(ctypes.windll.user32.MessageBoxW(None, question, NAME, style) == yes)


@contextmanager
def tray_icon(
    open_page: Callable[[], object], quit_program: Callable[[], object]
) -> Iterator[None]:
    """An icon next to the clock, for as long as the context lasts."""
    if sys.platform != "win32":
        raise NotImplementedError
    import pystray
    from PIL import Image

    # The default is also what a click on the icon does.
    menu = pystray.Menu(
        pystray.MenuItem("Open", lambda: open_page(), default=True),
        pystray.MenuItem("Quit", lambda: quit_program()),
    )
    with Image.open(ICON) as image:
        icon = pystray.Icon(NAME, image, NAME, menu)
        icon.run_detached()
        try:
            yield
        finally:
            icon.stop()
