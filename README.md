# monique

Monique is an animated desktop companion on Linux and includes a cross-platform
focus tracker. A background daemon watches which window
holds focus, records each stretch as a session in SQLite, and a live terminal
UI shows a real-time activity log plus a weekly usage chart. Events older than
30 days are pruned automatically.

## How it works

```
active window  ──►  collector  ──►  tracker  ──►  SQLite
 (per-OS poll)      (FocusEvent)   (sessions)      │
                                                   ▼
                                    stats  ──►  Bubble Tea UI
```

- **collector** polls the foreground window once a second. Platform logic sits
  behind build tags:
  - **Linux** — Hyprland IPC when available, else X11 via `xprop`
  - **macOS** — AppleScript (`System Events`); window titles need Accessibility permission
  - **Windows** — `user32.dll` (`GetForegroundWindow`)
- **tracker** collapses that stream into sessions: one row per continuous
  period a window held focus. It heartbeats every 30s, recovers any session
  left dangling by a crash, and prunes events older than 30 days (at startup
  and once a day).
- **stats / tui** render two views, refreshed once a second:
  - **live** — a chronological activity log, newest first
    (`started · app · window · duration`); the focused session is marked live.
  - **chart** — a horizontal bar per day of total focused time, each labelled
    with that day's most-active app. Toggle 7/30 days and scroll.

## Linux desktop companion

Install Python 3 with Tkinter. On Debian or Ubuntu, run:

```sh
sudo apt install python3-tk
```

If you use a custom Python installation, check that `python3 -c 'import tkinter'`
works in the same shell you use to launch Monique.
Create an [OpenAI API key](https://platform.openai.com/api-keys) with API access
and set it in the environment as `OPENAI_API_KEY` before launching Monique.
OpenAI API usage is billed through your API account.

```sh
mkdir -p bin
go build -o bin/monique ./cmd/monique
./bin/monique
```

A small creature appears near the bottom-right of your desktop. Drag it to
move it, click it to open chat, or right-click it to quit. Close the chat
window or press Escape to hide chat and return to the companion.

Monique uses `gpt-4.1-mini` by default. Set `OPENAI_MODEL` to choose another
model available to your API project. Chat sends messages and conversation
history to OpenAI to generate each reply. Monique keeps its conversation
history in memory until you quit Monique. Focus history and Spotify
metadata stay out of API requests.

### Spotify Now Playing

Install `playerctl` and open the Spotify desktop client on the same Linux
session. Monique shows the current track and artist, including when playback is
paused. It reads playback metadata through the local MPRIS session bus. Spotify
metadata stays out of chat. This view follows the local Spotify client. Playback
running only on another device is outside its scope.

## Focus tracker

```sh
./bin/monique tui      # track + terminal UI in one process
./bin/monique track    # headless tracker for background use
./bin/monique ui       # viewer, opens on the live activity log
./bin/monique chart    # viewer, opens on the weekly chart
```

The no-argument command still opens the combined terminal mode on macOS and
Windows. Run only one tracker at a time. The standalone viewers can read while
the tracker writes.

### Keys

- `c` — weekly chart (press again to toggle 7 / 30 days)
- `l` — live activity log
- `↑` / `↓`, `PgUp` / `PgDn` — scroll the chart
- `q` — quit

All focus commands read/write `./monique/monique.db` relative to the working
directory. If an older build left an executable at `./monique`, move that
executable into `bin/` so the tracker can create its data directory.

## Requirements

- Go 1.26.4+
- Linux: Hyprland or an X11 session with `xprop`
- macOS: grant Accessibility permission for window titles
- No external services — storage is pure-Go SQLite (`modernc.org/sqlite`)
