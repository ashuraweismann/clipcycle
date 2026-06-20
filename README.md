# ClipCycle

ClipCycle is a small Python clipboard history cycler. It watches copied text,
keeps a short in-memory history, and lets you move through clipboard entries
with global hotkeys.

## Install

```powershell
pip install -r requirements.txt
```

## Run

Double-click `run_clipcycle.bat`, or run:

```powershell
python src\clipcycle.py
```

You may need to run the terminal as administrator if Windows blocks global
keyboard hooks.

## Hotkeys

- `Ctrl+Alt+Up`: paste the next older clipboard item
- `Ctrl+Alt+Down`: paste the next newer clipboard item
- `Ctrl+Shift+Q`: quit ClipCycle
- `Space`, `Enter`, `Tab`, or `Esc`: reset the current cycling session

## How It Works

1. Copy text normally with `Ctrl+C`.
2. Move to any text field.
3. Hold `Ctrl+Alt`.
4. Press `Up` to paste older clipboard entries.
5. Press `Down` to move back toward newer clipboard entries.

ClipCycle stores clipboard history only while the program is running. It does
not save clipboard contents to disk.

## Options

```powershell
python src\clipcycle.py --max-history 20 --older-hotkey "ctrl+alt+left" --newer-hotkey "ctrl+alt+right"
```

Available options:

- `--max-history`: number of clipboard entries to remember
- `--older-hotkey`: hotkey used to paste older history
- `--newer-hotkey`: hotkey used to paste newer history
- `--quit-hotkey`: hotkey used to stop the app
- `--poll-interval`: seconds between clipboard checks
