# Contributing

Thanks for helping. Bug reports, fixes and small features are all welcome.

## Ground rules

- **One file, no dependencies.** `claude-sessions` is a single Python 3.9+ script that uses only the
  standard library, so people can install it with a plain download. Please keep it that way.
  `windows-curses` is the one optional extra, and only on Windows.
- **macOS, Linux and Windows.** If you change how files are read, moved or launched, think about
  all three systems. CI runs the tests on each.
- **Never lose data.** Deleting moves files to a trash folder, asks first, and skips sessions
  active in the last 10 minutes. Keep those guarantees.
- **Treat transcript text as untrusted.** Anything shown from a session (titles, branches, folders,
  excerpts) goes through `clean()` so it can't send escape codes to the terminal.

## Making a change

1. Fork the repo and create a branch.
2. Make your change. If it fixes a bug, add a test in `tests/test_claude_sessions.py` that fails without it.
3. Run the tests:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Try it on sample data without touching your real sessions: `CLAUDE_SESSIONS_ROOT` points the
   tool at another folder that holds `.claude*` profiles.

   ```bash
   CLAUDE_SESSIONS_ROOT=/tmp/sample ./claude-sessions --plain
   ```

5. Add a line to `CHANGELOG.md` under "Unreleased", then open a pull request that explains what
   changed and why.

## Releasing (maintainers)

1. Update `__version__` in `claude-sessions` and `version` in `.claude-plugin/plugin.json`.
2. Move the "Unreleased" notes in `CHANGELOG.md` under the new version.
3. Tag `vX.Y.Z` and create a GitHub release. Plugin users get the update when the marketplace
   refreshes, and the installer updates their copy the next time Claude Code starts.

## Claude Code's file format

The tool reads Claude Code's session files (`<profile>/projects/<folder>/<id>.jsonl`). That format
isn't a public API and can change between Claude Code releases. If a new release breaks something,
an issue with the Claude Code version (`claude --version`) and a few redacted lines of a transcript
helps a lot.
