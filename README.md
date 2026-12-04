# claude-sessions

One list of every [Claude Code](https://claude.com/claude-code) session on your machine, across all
your profiles. If you run several accounts or subscriptions with `CLAUDE_CONFIG_DIR`
(`~/.claude`, `~/.claude-work`, `~/.claude-personal`, …), each keeps its own sessions and
`claude --resume` only shows one profile at a time. `claude-sessions` shows them all together:

```
 Claude sessions · 312 · 1.8G · profile: all · sort: recent
   PROFILE  ACTIVE    TITLE                                      SIZE  BRANCH             PATH
   default  ● active  Fix login redirect loop                    4.2M  fix/login          ~/code/web-app
   work     12m ago   Add pagination to orders API               1.2M  feat/orders        ~/code/orders-api
   personal 3d ago    Blog post draft on caching                  88K  main               ~/notes
```

- **Resume with a click.** Click a row or press Enter. It opens `claude --resume` in the session's
  folder with the right profile.
- **Search.** Every word must appear in the session's messages, title, folder or branch. Matching
  excerpts are shown.
- **Clean up.** Shows each session's disk use, including tool output and undo history. You can
  delete old sessions; they are moved to the Trash, never removed outright.
- **macOS, Linux and Windows.** It's one Python file with no dependencies.

## Install

Pick one. Each needs Python 3.9 or later. The `python3` that ships with macOS is enough.

**1. As a Claude Code plugin (installs and updates itself)**

```
/plugin marketplace add itsmeprashant/claude-sessions
/plugin install claude-sessions@claude-sessions
```

The next time Claude Code starts, the plugin copies `claude-sessions` into `~/.local/bin`, the
folder Claude Code's own installer uses, and updates it whenever the plugin updates. Set
`CLAUDE_SESSIONS_NO_INSTALL=1` to turn that off.

**2. Download the file (macOS, Linux)**

```bash
mkdir -p ~/.local/bin
curl -fsSL https://raw.githubusercontent.com/itsmeprashant/claude-sessions/main/claude-sessions -o ~/.local/bin/claude-sessions
chmod +x ~/.local/bin/claude-sessions
```

**3. From a clone (any system)**

```bash
git clone https://github.com/itsmeprashant/claude-sessions.git
python3 claude-sessions/install.py        # Windows: py -3 claude-sessions\install.py
```

What the installer puts where:

| System | Installs | Notes |
|---|---|---|
| macOS, Linux | `~/.local/bin/claude-sessions` | If `~/.local/bin` isn't on your `PATH`, it tells you the line to add. |
| Windows | `%USERPROFILE%\.local\bin\claude-sessions.cmd` (PowerShell, cmd), a Git Bash launcher and `claude-sessions.py` | Adds the folder to your user `PATH` if it's missing (open a new terminal). For the full-screen list, also run `py -m pip install windows-curses`. Without it you get a numbered list to pick from. |

The installer never replaces a `claude-sessions` file it didn't install.

## Use

```bash
claude-sessions                  # full-screen list
claude-sessions login bug        # open with a search applied
claude-sessions --stats          # disk use per profile
claude-sessions --help           # everything else
```

| Key | Does |
|---|---|
| Enter or click | resume the session in its folder, with its profile |
| ↑ ↓ / j k, PgUp PgDn, mouse wheel | move |
| `/` | search (Esc clears it) |
| `p` | cycle the profile filter |
| `s` | cycle the sort: recent, oldest, size |
| Space, then `d` | mark sessions, then delete them (asks first) |
| `c` | copy the resume command |
| `q` | quit |

**Printed table**, for scripts and pipes, or when you prefer it:

```bash
claude-sessions --plain                       # 30 rows per page
claude-sessions --plain --page 2 -n 50
claude-sessions --plain --sort size -p work   # biggest sessions in one profile
claude-sessions --plain -r my-app --days 7    # one project, last week
claude-sessions --plain --resume 3            # print the command that reopens row 3
claude-sessions --plain --older-than 90 --delete all
```

`--resume` and `--delete` use the row numbers of the same listing, so pass the same search,
filters and sort that you listed with.

## How it finds sessions

Claude Code keeps each session as `<profile>/projects/<folder>/<session-id>.jsonl`. A profile is any
`~/.claude*` folder that has a `projects` folder in it: `~/.claude` is shown as `default`, and
`~/.claude-work` as `work`. To resume, it runs `claude --resume <id>` in the session's folder. It
sets `CLAUDE_CONFIG_DIR` for every profile except the default one.

## Deleting

Delete always asks first, and it skips sessions active in the last 10 minutes. It moves the
transcript with the session's tool output, file history and environment folders:

- macOS: to `~/.Trash`
- Linux and Windows: to `~/.claude-sessions-trash`

To restore a session, move its files back into the profile folder; the paths are kept.

## Privacy and safety

- It only reads files under your home folder, and nothing leaves your machine.
- Text from transcripts is cleaned before it's shown, so escape codes hidden in a quoted web page or file
  can't control your terminal.

## Development

```bash
python3 -m unittest discover -s tests -v
```

The tests use only the standard library. GitHub Actions runs them on macOS, Linux and Windows.
`CLAUDE_SESSIONS_ROOT` points the tool at a different home folder, which is useful for trying it
on sample data.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security
problems privately, as described in [SECURITY.md](SECURITY.md).

## Disclaimer

This is an independent community project. It is not affiliated with or endorsed by Anthropic.
"Claude" and "Claude Code" are trademarks of Anthropic. The tool reads Claude Code's local session
files, which are not a public API and may change between Claude Code releases.

## License

[MIT](LICENSE)
