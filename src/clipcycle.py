import argparse
import signal
import sys
import threading
import time
from dataclasses import dataclass, field

import keyboard
import pyperclip


RESET_KEYS = ("space", "enter", "tab", "esc")
MODIFIER_KEYS = ("ctrl", "alt")


@dataclass
class ClipboardCycler:
    max_history: int = 10
    poll_interval: float = 0.35
    older_hotkey: str = "ctrl+alt+up"
    newer_hotkey: str = "ctrl+alt+down"
    quit_hotkey: str = "ctrl+shift+q"
    history: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._current_index = -1
        self._last_seen = ""
        self._cycling = False
        self._suppress_modifier_reset = False
        self._running = threading.Event()
        self._running.set()
        self._lock = threading.Lock()

    def start(self) -> None:
        self._register_hotkeys()
        print("ClipCycle is running.")
        print(
            "Copy text normally, then hold Ctrl+Alt and use Up/Down "
            "to cycle clipboard history."
        )
        print(f"Older item: {self.older_hotkey}")
        print(f"Newer item: {self.newer_hotkey}")
        print(f"Press {self.quit_hotkey} or Ctrl+C in this window to quit.")

        monitor = threading.Thread(target=self._monitor_clipboard, daemon=True)
        monitor.start()

        while self._running.is_set():
            time.sleep(0.2)

        keyboard.unhook_all()
        print("ClipCycle stopped.")

    def stop(self) -> None:
        self._running.clear()

    def _register_hotkeys(self) -> None:
        keyboard.add_hotkey(self.older_hotkey, self.cycle_older, suppress=True)
        keyboard.add_hotkey(self.newer_hotkey, self.cycle_newer, suppress=True)
        keyboard.add_hotkey(self.quit_hotkey, self.stop)

        for key in RESET_KEYS:
            keyboard.on_press_key(key, self.reset_cycle)

        for key in MODIFIER_KEYS:
            keyboard.on_release_key(key, self.reset_cycle)

    def _monitor_clipboard(self) -> None:
        while self._running.is_set():
            try:
                current = pyperclip.paste()
            except pyperclip.PyperclipException:
                current = ""

            if isinstance(current, str) and current and current != self._last_seen:
                self._remember(current)

            time.sleep(self.poll_interval)

    def _remember(self, text: str) -> None:
        with self._lock:
            if text in self.history:
                self.history.remove(text)

            self.history.insert(0, text)
            del self.history[self.max_history :]

            self._last_seen = text
            self._current_index = -1
            self._cycling = False

    def cycle_older(self) -> None:
        self._cycle(direction=1)

    def cycle_newer(self) -> None:
        self._cycle(direction=-1)

    def _cycle(self, direction: int) -> None:
        with self._lock:
            if not self.history:
                return

            if self._cycling:
                self._current_index = (self._current_index + direction) % len(self.history)
            elif direction > 0:
                self._current_index = 1 if len(self.history) > 1 else 0
            else:
                self._current_index = 0

            text = self.history[self._current_index]
            self._last_seen = text
            self._cycling = True

        try:
            self._suppress_modifier_reset = True
            pyperclip.copy(text)
            self._release_paste_modifiers()
            keyboard.send("ctrl+v")
            time.sleep(0.05)
            self._select_pasted_text(text)
        except pyperclip.PyperclipException as error:
            print(f"Clipboard access failed while cycling: {error}", file=sys.stderr)
        except Exception as error:
            print(f"Could not send cycle hotkey actions: {error}", file=sys.stderr)
        finally:
            self._suppress_modifier_reset = False

    def _release_paste_modifiers(self) -> None:
        for key in MODIFIER_KEYS:
            keyboard.release(key)

    def _select_pasted_text(self, text: str) -> None:
        if not text:
            return

        keyboard.press("shift")
        try:
            for _ in range(len(text)):
                keyboard.send("left")
        finally:
            keyboard.release("shift")

    def reset_cycle(self, _event=None) -> None:
        if self._suppress_modifier_reset:
            return

        with self._lock:
            if self._cycling:
                self._current_index = -1
                self._cycling = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A tiny clipboard history cycler controlled by a global hotkey."
    )
    parser.add_argument(
        "--max-history",
        type=int,
        default=10,
        help="maximum number of clipboard entries to remember",
    )
    parser.add_argument(
        "--older-hotkey",
        default="ctrl+alt+up",
        help="global hotkey used to paste older clipboard history",
    )
    parser.add_argument(
        "--newer-hotkey",
        default="ctrl+alt+down",
        help="global hotkey used to paste newer clipboard history",
    )
    parser.add_argument(
        "--quit-hotkey",
        default="ctrl+shift+q",
        help="global hotkey used to stop ClipCycle",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=0.35,
        help="seconds between clipboard checks",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.max_history < 1:
        print("--max-history must be at least 1.", file=sys.stderr)
        return 2

    if args.poll_interval <= 0:
        print("--poll-interval must be greater than 0.", file=sys.stderr)
        return 2

    cycler = ClipboardCycler(
        max_history=args.max_history,
        poll_interval=args.poll_interval,
        older_hotkey=args.older_hotkey,
        newer_hotkey=args.newer_hotkey,
        quit_hotkey=args.quit_hotkey,
    )

    signal.signal(signal.SIGINT, lambda _signum, _frame: cycler.stop())

    try:
        cycler.start()
    except Exception as error:
        print(f"Could not start ClipCycle: {error}", file=sys.stderr)
        print("Try running the terminal as administrator.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
