# Changelog

## Unreleased

## 1.0.0 (2026-12-04)

First public release.

- One list of Claude Code sessions across every profile (`~/.claude`, `~/.claude-*`): profile, last active, title, size, branch, folder.
- Full-screen list: click or Enter resumes a session in its folder with its profile; search, profile filter, sort, mark and delete.
- Printed table (`--plain`) with pages, `--stats`, `--resume ROW`, `--delete ROWS`.
- Delete moves files to the Trash and never touches sessions active in the last 10 minutes.
- macOS, Linux and Windows. Python 3.9+, standard library only (`windows-curses` for the full-screen list on Windows).
- Claude Code plugin that installs and updates the command automatically.
