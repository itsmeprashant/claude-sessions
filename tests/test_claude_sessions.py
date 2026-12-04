"""Tests for claude-sessions and install.py. Standard library only:
python3 tests/run.py"""
import importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, time, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "claude-sessions")
INSTALLER = os.path.join(REPO, "install.py")
WINDOWS = sys.platform == "win32"
DAY = 86400


def load(root):
    """Import the script (it has no .py extension) with ROOT pointing at a test home."""
    os.environ["CLAUDE_SESSIONS_ROOT"] = root
    loader = importlib.machinery.SourceFileLoader("claude_sessions", SCRIPT)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("claude_sessions", loader))
    loader.exec_module(mod)
    return mod


def write_session(root, profile, sid, cwd, title, branch="main", messages=(), age_days=1.0, extra=()):
    """A transcript in Claude Code's compact JSONL format."""
    folder = ".claude" if profile == "default" else ".claude-" + profile
    proj = os.path.join(root, folder, "projects", "".join(c if c.isalnum() else "-" for c in cwd))
    os.makedirs(proj, exist_ok=True)
    path = os.path.join(proj, sid + ".jsonl")
    lines = [{"type": "user", "cwd": cwd, "gitBranch": branch, "message": {"content": m}} for m in messages]
    lines += [{"type": "ai-title", "aiTitle": title}] + list(extra)
    with open(path, "w", encoding="utf-8") as f:
        for o in lines:
            f.write(json.dumps(o, separators=(",", ":")) + "\n")
    t = time.time() - age_days * DAY
    os.utime(path, (t, t))
    return path


def run(args, root, **env):
    # -I (isolated, as installs run it) ignores PYTHONIOENCODING, so ask for UTF-8 output with -X utf8.
    # Otherwise Windows writes piped output in its ANSI code page (cp1252).
    e = dict(os.environ, CLAUDE_SESSIONS_ROOT=root, **env)
    return subprocess.run([sys.executable, "-I", "-X", "utf8", SCRIPT, *args], capture_output=True,
                          text=True, encoding="utf-8", env=e, timeout=60)


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.work = os.path.join(self.root, "code")
        self.web, self.api = os.path.join(self.work, "web"), os.path.join(self.work, "api")
        os.makedirs(self.web), os.makedirs(self.api)
        write_session(self.root, "default", "s1", self.web, "Fix login redirect", "fix/login",
                      ["the login page loops", "Error 401 after redirect"], age_days=1)
        write_session(self.root, "work", "s2", self.api, "Orders pagination", "feat/orders",
                      ["add pagination to orders"], age_days=3)
        write_session(self.root, "personal", "s3", self.web, "Old notes", "main",
                      ["nothing much"], age_days=200)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)


class TestListing(Base):
    def test_profiles_found(self):
        cs = load(self.root)
        self.assertEqual(sorted(cs.profiles()), ["default", "personal", "work"])

    def test_plain_lists_newest_first(self):
        r = run(["--plain"], self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        order = [t for t in ("Fix login redirect", "Orders pagination", "Old notes") if t in r.stdout]
        self.assertEqual(len(order), 3)
        self.assertLess(r.stdout.index("Fix login"), r.stdout.index("Orders"))
        self.assertLess(r.stdout.index("Orders"), r.stdout.index("Old notes"))

    def test_profile_and_age_filters(self):
        self.assertNotIn("Fix login", run(["--plain", "-p", "work"], self.root).stdout)
        out = run(["--plain", "--older-than", "30"], self.root).stdout
        self.assertIn("Old notes", out)
        self.assertNotIn("Orders", out)

    def test_stats(self):
        r = run(["--stats"], self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("TOTAL", r.stdout)

    def test_meta_custom_title_wins(self):
        p = write_session(self.root, "default", "s4", self.web, "AI title",
                          extra=[{"type": "custom-title", "customTitle": "My title"}])
        cs = load(self.root)
        self.assertEqual(cs.read_meta(p)["title"], "My title")

    def test_version(self):
        self.assertIn("claude-sessions", run(["--version"], self.root).stdout)


class TestSearch(Base):
    def test_every_word_must_match(self):
        out = run(["--plain", "login", "401"], self.root).stdout
        self.assertIn("Fix login redirect", out)
        self.assertNotIn("Orders", out)
        self.assertIn("no matching", run(["--plain", "login", "pagination"], self.root).stdout)

    def test_case_insensitive_and_snippet(self):
        out = run(["--plain", "ERROR"], self.root).stdout
        self.assertIn("Fix login redirect", out)
        self.assertIn("you: Error 401", out)

    def test_term_across_read_chunks(self):
        cs = load(self.root)
        path = os.path.join(self.root, "big.txt")
        with open(path, "wb") as f:
            f.write(b"x" * ((1 << 20) - 3) + b"NeedleHere" + b"y" * 100)
        self.assertTrue(cs.file_has_all(path, ["needlehere"]))
        self.assertFalse(cs.file_has_all(path, ["needlehere", "missing"]))


class TestSafety(Base):
    EVIL = "\x1b]52;c;ZXZpbA==\x07\x1b]0;pwned\x07"

    def test_control_characters_never_printed(self):
        write_session(self.root, "default", "s9", self.web, "title" + self.EVIL, "br" + self.EVIL,
                      ["secret " + self.EVIL], age_days=0.5)
        for args in (["--plain"], ["--plain", "secret"], ["--stats"]):
            out = run(args, self.root).stdout
            self.assertNotIn("\x1b", out, args)
            self.assertNotIn("\x07", out, args)

    def test_resume_command_quoting(self):
        cs = load(self.root)
        e = {"profile": "work", "dir": "/h/.claude-work", "cwd": "/h/it's here", "id": "abc"}
        cs.WINDOWS = False
        self.assertEqual(cs.resume_cmd(e),
                         "cd '/h/it'\"'\"'s here' && CLAUDE_CONFIG_DIR=/h/.claude-work claude --resume abc")
        cs.WINDOWS = True
        e = {"profile": "work", "dir": r"C:\h\.claude-work", "cwd": r"C:\h\it's here", "id": "abc"}
        self.assertEqual(cs.resume_cmd(e),
                         r"Set-Location 'C:\h\it''s here'; $env:CLAUDE_CONFIG_DIR='C:\h\.claude-work'; "
                         "claude --resume abc")

    def test_resume_refuses_control_characters_in_folder(self):
        cs = load(self.root)
        e = {"profile": "work", "dir": "/h", "cwd": "/h/x\x1b]0;t\x07", "id": "abc"}
        self.assertNotIn("\x1b", cs.resume_cmd(e))


class TestDelete(Base):
    def test_delete_moves_to_trash(self):
        r = run(["--plain", "--older-than", "30", "--delete", "all", "--yes"], self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Moved 1 session", r.stdout)
        self.assertNotIn("Old notes", run(["--plain"], self.root).stdout)
        trash = ".Trash" if sys.platform == "darwin" else ".claude-sessions-trash"
        moved = [f for _, _, fs in os.walk(os.path.join(self.root, trash)) for f in fs]
        self.assertIn("s3.jsonl", moved)

    def test_recent_sessions_are_protected(self):
        write_session(self.root, "default", "s5", self.web, "Running now", age_days=0)
        r = run(["--plain", "--delete", "1", "--yes"], self.root)
        self.assertIn("active in the last 10 minutes", r.stdout)
        self.assertIn("Running now", run(["--plain"], self.root).stdout)


class TestResume(Base):
    def test_launch_runs_claude_in_folder_with_profile(self):
        out = os.path.join(self.root, "claude-args.json")
        fake = os.path.join(self.root, "fakeclaude.py")
        with open(fake, "w") as f:
            f.write("import json, os, sys\n"
                    f"json.dump({{'args': sys.argv[1:], 'cwd': os.getcwd(), "
                    f"'cfg': os.environ.get('CLAUDE_CONFIG_DIR')}}, open({out!r}, 'w'))\n")
        if WINDOWS:
            claude = os.path.join(self.root, "fakeclaude.cmd")
            with open(claude, "w") as f:
                f.write(f'@"{sys.executable}" "{fake}" %*\r\n')
        else:
            claude = os.path.join(self.root, "fakeclaude")
            with open(claude, "w") as f:
                f.write(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n')
            os.chmod(claude, 0o755)
        code = ("import importlib.machinery as m, importlib.util as u\n"
                f"l = m.SourceFileLoader('cs', {SCRIPT!r}); cs = u.module_from_spec(u.spec_from_loader('cs', l)); l.exec_module(cs)\n"
                "e = [x for x in cs.load_entries(cs.profiles(), type('A', (), dict(profile='work', days=None, older_than=None, repo=None))())][0]\n"
                "cs.ensure_meta(e); cs.launch(e)\n")
        env = dict(os.environ, CLAUDE_SESSIONS_ROOT=self.root, CLAUDE_SESSIONS_CLAUDE=claude)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(out) as f:
            got = json.load(f)
        self.assertEqual(got["args"], ["--resume", "s2"])
        self.assertEqual(os.path.realpath(got["cwd"]), os.path.realpath(self.api))
        self.assertEqual(os.path.realpath(got["cfg"]), os.path.realpath(os.path.join(self.root, ".claude-work")))


class TestInstaller(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.bin = os.path.join(self.home, ".local", "bin")
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home,
                        PATH=self.bin + os.pathsep + os.environ.get("PATH", ""))  # on PATH: no registry change
        self.env.pop("CLAUDE_SESSIONS_NO_INSTALL", None)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def install(self, **extra):
        r = subprocess.run([sys.executable, "-I", INSTALLER], capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           env=dict(self.env, **extra), timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def target(self):
        return os.path.join(self.bin, "claude-sessions.py" if WINDOWS else "claude-sessions")

    def test_first_install_then_quiet(self):
        first = self.install()
        self.assertIn("claude-sessions installed", json.loads(first)["systemMessage"])
        with open(self.target(), "rb") as a, open(SCRIPT, "rb") as b:
            self.assertEqual(a.read(), b.read())
        self.assertEqual(self.install(), "")

    def test_installed_command_runs(self):
        self.install()
        cmd = os.path.join(self.bin, "claude-sessions.cmd" if WINDOWS else "claude-sessions")
        r = subprocess.run([cmd, "--version"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=self.env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("claude-sessions", r.stdout)

    def test_update_is_quiet(self):
        self.install()
        with open(self.target(), "ab") as f:
            f.write(b"\n# older version\n")
        self.assertEqual(self.install(), "")
        with open(self.target(), "rb") as a, open(SCRIPT, "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_leaves_someone_elses_file_alone(self):
        os.makedirs(self.bin)
        with open(self.target(), "w") as f:
            f.write("not ours\n")
        self.assertEqual(self.install(), "")
        with open(self.target()) as f:
            self.assertEqual(f.read(), "not ours\n")

    def test_opt_out(self):
        self.assertEqual(self.install(CLAUDE_SESSIONS_NO_INSTALL="1"), "")
        self.assertFalse(os.path.exists(self.target()))


if __name__ == "__main__":
    unittest.main()
