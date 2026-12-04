# Security

## Reporting a problem

Please **don't** open a public issue for a security problem. Use GitHub's private reporting:
the repository's **Security** tab → **Report a vulnerability**. You'll get a reply within a week.

Useful details: your OS, Python version, `claude-sessions --version`, and how to reproduce it.

## What the tool does with your data

- It reads Claude Code's session files under your home folder (`~/.claude*`). It sends nothing
  over the network.
- It writes only when you delete sessions (they're moved to a trash folder) and when the installer
  copies the command into `~/.local/bin`. On Windows the installer may add that folder to your
  user `PATH`.
- Text from transcripts is treated as untrusted and stripped of control characters before it's
  shown.

## Supported versions

Only the latest release gets fixes.
