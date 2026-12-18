# actions_windows.py
# Windows commands: every app Nova can open or close, written here by hand.
# Install locations for some of these vary by machine and by how the app was
# installed (installer vs. Microsoft Store), so each one can be overridden
# with an environment variable. If auto-detection fails, set the variable
# named in its comment to the full .exe path and restart Nova.

import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

HOME = Path.home()
DEBUG_PORT = 9222
DEBUG_URL = f"http://127.0.0.1:{DEBUG_PORT}"
TIMEOUT_SECONDS = 15

# Chrome's remote-debugging port is ignored on the default profile in recent
# Chrome versions (the same issue we hit with Brave on Sherpa), so Nova uses
# its own profile. Sign in to any sites you want tab control for, once, in
# the window Nova opens.
CHROME_PROFILE = Path(os.environ.get(
    "NOVA_CHROME_PROFILE", Path(os.environ.get("LOCALAPPDATA", HOME)) / "Nova" / "chrome-profile"))


def _first_existing(*candidates: str) -> str | None:
    """Return the first path that exists, or None if none do."""
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def chrome_path() -> str:
    """Find Chrome. NOVA_CHROME overrides everything else."""
    return (
        os.environ.get("NOVA_CHROME")
        or shutil.which("chrome")
        or _first_existing(
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        )
        or "chrome"   # last resort: hope it's on PATH, and report clearly if not
    )


def chrome_command(*urls: str) -> list[str]:
    return [chrome_path(), f"--remote-debugging-port={DEBUG_PORT}", f"--user-data-dir={CHROME_PROFILE}", *urls]


def debug_port_open() -> bool:
    """True if a Chrome started by Nova is answering on the remote-control port."""
    try:
        with urllib.request.urlopen(f"{DEBUG_URL}/json/version", timeout=1):
            return True
    except OSError:
        return False


def mt5_path() -> str:
    """Find MetaTrader 5. Nearly always needs NOVA_MT5 set, since the folder
    name includes the broker's name (e.g. 'MetaTrader 5 - XYZ Broker')."""
    return (
        os.environ.get("NOVA_MT5")
        or _first_existing(r"C:\Program Files\MetaTrader 5\terminal64.exe")
        or r"C:\Program Files\MetaTrader 5\terminal64.exe"
    )


def knime_path() -> str:
    """Find KNIME. Set NOVA_KNIME if this guess is wrong for his install."""
    return (
        os.environ.get("NOVA_KNIME")
        or shutil.which("knime")
        or _first_existing(r"C:\Program Files\KNIME\knime.exe")
        or r"C:\Program Files\KNIME\knime.exe"
    )


def power_bi_path() -> str | None:
    """Find Power BI Desktop, or None if it was installed from the Microsoft
    Store, which has no fixed .exe path. NOVA_POWER_BI overrides both cases."""
    override = os.environ.get("NOVA_POWER_BI")
    if override:
        return override
    return _first_existing(r"C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe")


def pgadmin_path() -> str | None:
    """Find pgAdmin. Several version-numbered folders are tried; set
    NOVA_PGADMIN directly if none match, or if psql in a terminal is preferred."""
    override = os.environ.get("NOVA_PGADMIN")
    if override:
        return override
    base = Path(r"C:\Program Files\pgAdmin 4")
    if base.exists():
        for runtime in sorted(base.glob("*/runtime/pgAdmin4.exe"), reverse=True):
            return str(runtime)
    return None


ACTIONS = {
    # ---- apps that are always on PATH ----
    "open notepad": {
        "command": ["notepad.exe"],
        "confirm": False,
        "background": True,
        "process": "notepad.exe",
        "reply": "Opening Notepad.",
        "already_open": "Notepad is already open.",
    },
    "close notepad": {
        "command": ["taskkill", "/IM", "notepad.exe", "/F"],
        "confirm": True,   # closing can discard unsaved text
        "reply": "Closing Notepad.",
    },

    "open command prompt": {
        "command": ["cmd.exe"],
        "confirm": False,
        "background": True,
        "reply": "Opening the command prompt.",
    },
    "close command prompt": {
        "command": ["taskkill", "/IM", "cmd.exe", "/F"],
        "confirm": True,
        "reply": "Closing the command prompt.",
    },

    # Opens a Python prompt with a distinct window title, so "close python" can
    # find that one window rather than every cmd.exe window on the machine.
    "open python": {
        "command": ["cmd.exe", "/K", "title Nova Python && python"],
        "confirm": False,
        "background": True,
        "reply": "Opening Python.",
    },
    "close python": {
        # Closes only the window with that title, not every command prompt.
        "command": ["taskkill", "/FI", "WINDOWTITLE eq Nova Python*", "/F"],
        "confirm": True,   # could lose unsaved work in a running script
        "reply": "Closing Python.",
    },

    # ---- Chrome, via the remote-control port ----
    "open chrome": {
        "command": chrome_command,   # a function: built fresh each time, so NOVA_CHROME can change at runtime
        "confirm": False,
        "background": True,
        "is_open": debug_port_open,
        "reply": "Opening Chrome.",
        "already_open": "Chrome is already open.",
    },
    "close chrome": {
        "command": ["taskkill", "/IM", "chrome.exe", "/F"],
        "confirm": True,
        "reply": "Closing Chrome.",
    },

    # ---- apps whose install path varies by machine ----
    "open metatrader": {
        "command": lambda: [mt5_path()],
        "confirm": False,
        "background": True,
        "process": "terminal64.exe",
        "reply": "Opening MetaTrader.",
        "already_open": "MetaTrader is already open.",
    },
    "close metatrader": {
        "command": ["taskkill", "/IM", "terminal64.exe", "/F"],
        "confirm": True,   # could interrupt an open chart or a pending action
        "reply": "Closing MetaTrader.",
    },

    "open knime": {
        "command": lambda: [knime_path()],
        "confirm": False,
        "background": True,
        "process": "knime.exe",
        "reply": "Opening KNIME.",
        "already_open": "KNIME is already open.",
    },
    "close knime": {
        "command": ["taskkill", "/IM", "knime.exe", "/F"],
        "confirm": True,
        "reply": "Closing KNIME.",
    },

    "open power bi": {
        "command": lambda: [power_bi_path()] if power_bi_path() else None,
        "confirm": False,
        "background": True,
        "process": "PBIDesktop.exe",
        "reply": "Opening Power BI.",
        "already_open": "Power BI is already open.",
        "not_found": (
            "I can't find Power BI Desktop. If it was installed from the Microsoft "
            "Store, set the NOVA_POWER_BI environment variable to its .exe path."
        ),
    },
    "close power bi": {
        "command": ["taskkill", "/IM", "PBIDesktop.exe", "/F"],
        "confirm": True,   # an unsaved report could be open
        "reply": "Closing Power BI.",
    },

    "open pgadmin": {
        "command": lambda: [pgadmin_path()] if pgadmin_path() else None,
        "confirm": False,
        "background": True,
        "process": "pgAdmin4.exe",
        "reply": "Opening pgAdmin.",
        "already_open": "pgAdmin is already open.",
        "not_found": "I can't find pgAdmin. Set NOVA_PGADMIN to its .exe path.",
    },
    "close pgadmin": {
        "command": ["taskkill", "/IM", "pgAdmin4.exe", "/F"],
        "confirm": False,
        "reply": "Closing pgAdmin.",
    },
}

# Tab actions use Chrome's remote-control port, so they close one tab instead
# of the whole browser. Which sites to list is up to him; these three are a
# starting point and more can be added the same way.
TAB_ACTIONS = {
    "open gmail": {
        "tab": "mail.google.com", "verb": "open", "url": "https://mail.google.com",
        "confirm": False, "reply": "Opening Gmail.",
        "already_open": "Gmail is already open. Switching to it.",
    },
    "close gmail": {
        "tab": "mail.google.com", "verb": "close", "confirm": False, "reply": "Closing Gmail.",
    },
}
ACTIONS = {**ACTIONS, **TAB_ACTIONS}


def is_running(process_name: str) -> bool:
    """True if a process with exactly this image name is running."""
    result = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH"],
        capture_output=True, text=True,
    )
    return process_name.lower() in result.stdout.lower()


def start_detached(command: list[str]) -> None:
    """Start a program and return at once. It keeps running after Nova exits."""
    # These flags exist only when Python itself runs on Windows. Guarded like this
    # so the rest of this module can still be imported and unit-tested elsewhere.
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(command, creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def find_tabs(fragment: str) -> list[dict]:
    """Open tabs whose address contains the fragment. Raises OSError if Chrome
    isn't running with the debugging port."""
    with urllib.request.urlopen(f"{DEBUG_URL}/json", timeout=2) as response:
        tabs = json.load(response)
    return [t for t in tabs if t.get("type") == "page" and fragment in t.get("url", "")]


def _call_chrome(path: str) -> None:
    with urllib.request.urlopen(f"{DEBUG_URL}{path}", timeout=2):
        pass


def run_tab_action(action: dict) -> str:
    try:
        matches = find_tabs(action["tab"])
    except OSError:
        if action["verb"] == "close":
            return "Chrome isn't open with remote control on, so I can't close tabs."
        matches = []

    if action["verb"] == "open":
        if matches:
            try:
                _call_chrome(f"/json/activate/{matches[0]['id']}")
            except OSError:
                return "Chrome stopped answering before I could switch tabs."
            return action["already_open"]
        try:
            start_detached(chrome_command(action["url"]))
        except FileNotFoundError:
            return "I couldn't find Chrome on this computer."
        return action["reply"]

    if not matches:
        return f"No {action['tab']} tab is open."
    try:
        for tab in matches:
            _call_chrome(f"/json/close/{tab['id']}")
    except OSError:
        return "Chrome stopped answering before I could close the tab."
    return action["reply"]


def run_action(name: str) -> str:
    """Run one approved action and return a sentence describing the result."""
    if name not in ACTIONS:
        return "I don't know how to do that."

    action = ACTIONS[name]

    if "tab" in action:
        return run_tab_action(action)

    command = action["command"]
    if callable(command):          # some paths are only known at run time
        command = command()
        if command is None:
            return action.get("not_found", "I couldn't find that program on this computer.")

    try:
        if action.get("background"):
            is_open = action.get("is_open")
            process = action.get("process")
            if (is_open and is_open()) or (process and is_running(process)):
                return action["already_open"]
            start_detached(command)
            return action["reply"]

        result = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    except FileNotFoundError:
        return f"I couldn't find the program '{command[0]}'."
    except OSError as error:
        return f"That didn't work. {error}"
    except subprocess.TimeoutExpired:
        return "That took too long, so I stopped it."

    if result.returncode != 0 and not action.get("ignore_errors"):
        # taskkill returns 128 when nothing matching was running.
        if command[0] == "taskkill" and result.returncode == 128:
            return "That app doesn't seem to be running."
        details = result.stderr.strip() or "No details were given."
        return f"That didn't work. {details}"

    return action["reply"]
