"""Kitty global watcher: continuously snapshot all OS windows/tabs/windows
to ~/.kitty-sessions/last-autosave.kitty-session so `startup_session` can restore
them after a reboot or crash."""
import os
from typing import Any

from kitty.boss import Boss
from kitty.window import Window

SESSION = os.path.expanduser('~/.kitty-sessions/last-autosave.kitty-session')
DELAY = 2.0  # debounce seconds
_pending = False


def _save(boss: Boss) -> None:
    from kitty.session import default_save_as_session_opts, save_as_session_part2
    from kitty.config import atomic_save
    opts = default_save_as_session_opts()
    opts.use_foreground_process = True
    opts.save_only = True
    text = '\n'.join(boss.serialize_state_as_session(SESSION, opts))
    if 'launch' not in text:  # kitty is closing / nothing to save: keep last good snapshot
        return
    os.makedirs(os.path.dirname(SESSION), exist_ok=True)
    atomic_save(text.encode(), SESSION)


def _schedule(boss: Boss) -> None:
    global _pending
    if _pending:
        return
    _pending = True

    def run(_: Any = None) -> None:
        global _pending
        _pending = False
        try:
            _save(boss)
        except Exception:
            pass

    from kitty.fast_data_types import add_timer
    add_timer(run, DELAY, False)


def on_load(boss: Boss, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_focus_change(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_close(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_title_change(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_cmd_startstop(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_tab_bar_dirty(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)
