"""Install or update the claude-sessions command for this user.

Run by the claude-sessions Claude Code plugin's SessionStart hook each time Claude Code
starts, and safe to run by hand: `python3 install.py` (or `py -3 install.py` on Windows).

- Copies claude-sessions into ~/.local/bin (the folder Claude Code's own installer uses).
  On Windows it also writes claude-sessions.cmd and a Git Bash launcher next to it.
- Does nothing when the installed copy is already current, so it is quick.
- Never replaces a claude-sessions file it did not install.
- Set CLAUDE_SESSIONS_NO_INSTALL=1 to turn it off.

Prints nothing on stdout except, after a first install, one JSON line with a message
for the user: a SessionStart hook's plain stdout would be added to Claude's context.
"""
import json, os, stat, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "claude-sessions")   # next to this file, in the repo and in the plugin
MARK = b"Browse, search, resume and clean up Claude Code sessions"
WINDOWS = sys.platform == "win32"


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def write(path, data, executable=False):
    """Write atomically: a half-written file must never be left in place."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    if executable:
        os.chmod(tmp, os.stat(tmp).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    os.replace(tmp, path)


def ours(path):
    """True when nothing is there yet or the file there is one we installed."""
    data = read(path)
    return data is None or MARK in data or b"claude-sessions.py" in data


def on_path(folder):
    want = os.path.normcase(os.path.normpath(folder))
    return any(os.path.normcase(os.path.normpath(os.path.expanduser(p))) == want
               for p in os.environ.get("PATH", "").split(os.pathsep) if p)


def add_to_windows_path(folder):
    """Add folder to the user's PATH (HKCU), like an installer would. New terminals see it."""
    import ctypes, winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                        winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            value, kind = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            value, kind = "", winreg.REG_EXPAND_SZ
        parts = [p for p in value.split(";") if p]
        if any(os.path.normcase(os.path.expandvars(p).rstrip("\\")) == os.path.normcase(folder)
               for p in parts):
            return False
        winreg.SetValueEx(key, "Path", 0, kind, ";".join(parts + [folder]))
    HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG = 0xFFFF, 0x1A, 0x2
    ctypes.windll.user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment",
                                             SMTO_ABORTIFHUNG, 2000, ctypes.byref(ctypes.c_ulong()))
    return True


def current_python(cmd_file):
    """The Python an earlier install's launcher uses, if it still exists."""
    data = read(cmd_file)
    if data and data.startswith(b'@"'):
        py = data[2:].split(b'"', 1)[0].decode("utf-8", "replace")
        if os.path.isfile(py):
            return py
    return None


def install():
    script = read(SOURCE)
    if script is None:
        return None
    bin_dir = os.path.join(os.path.expanduser("~"), ".local", "bin")
    os.makedirs(bin_dir, exist_ok=True)

    if WINDOWS:
        target = os.path.join(bin_dir, "claude-sessions.py")
        # Keep the Python already in use, so python3 and py runs don't take turns.
        py = current_python(os.path.join(bin_dir, "claude-sessions.cmd")) or sys.executable
        files = {
            target: (script, False),
            # cmd.exe and PowerShell find claude-sessions.cmd through PATHEXT.
            os.path.join(bin_dir, "claude-sessions.cmd"):
                (f'@"{py}" -I "%~dp0claude-sessions.py" %*\r\n'.encode("utf-8"), False),
            # Git Bash ignores .cmd files without the extension; give it a shell launcher.
            os.path.join(bin_dir, "claude-sessions"):
                ('#!/bin/sh\nexec "{}" -I "$(dirname "$0")/claude-sessions.py" "$@"\n'
                 .format(py.replace("\\", "/")).encode("utf-8"), True),
        }
    else:
        target = os.path.join(bin_dir, "claude-sessions")
        files = {target: (script, True)}

    if not all(ours(p) for p in files):
        return None                       # someone else's claude-sessions: leave it alone
    first = read(target) is None
    changed = False
    for path, (data, exe) in files.items():
        if read(path) != data:
            write(path, data, exe)
            changed = True
    if not changed or not first:
        return None                       # already current, or a quiet update

    shown = os.path.join("~", ".local", "bin")
    msg = f"claude-sessions installed in {shown}. Run `claude-sessions` in a terminal to browse your sessions."
    if not on_path(bin_dir):
        if WINDOWS:
            if add_to_windows_path(bin_dir):
                msg += " It was added to your PATH: open a new terminal first."
        else:
            msg += (f" {shown} is not on your PATH yet: add "
                    "export PATH=\"$HOME/.local/bin:$PATH\" to ~/.zshrc or ~/.bashrc.")
    if WINDOWS:
        try:
            import curses  # noqa: F401
        except ImportError:
            msg += " For the full-screen list with mouse support, run: py -m pip install windows-curses"
    return msg


def main():
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return
    if os.environ.get("CLAUDE_SESSIONS_NO_INSTALL"):
        return
    try:
        msg = install()
    except Exception as err:              # never get in the way of starting Claude
        print(f"claude-sessions install skipped: {err}", file=sys.stderr)
        return
    if msg:
        print(json.dumps({"systemMessage": msg}))


if __name__ == "__main__":
    main()
