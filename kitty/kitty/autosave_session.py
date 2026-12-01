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


def _is_plain_launch(boss: Boss) -> bool:
    # Instances started for a specific command (e.g. waybar's `kitty -e nmtui`)
    # or a custom --class/--session must never overwrite the saved main layout.
    a = boss.args
    return not (a.args or a.session or (a.cls and a.cls != 'kitty'))


def _save(boss: Boss) -> None:
    if not _is_plain_launch(boss):
        return
    from kitty.session import default_save_as_session_opts, save_as_session_part2
    from kitty.config import atomic_save
    opts = default_save_as_session_opts()
    opts.use_foreground_process = True
    opts.save_only = True
    text = '\n'.join(boss.serialize_state_as_session(SESSION, opts))
    # never persist kitty's own UI overlays (config-error popups, etc.)
    text = '\n'.join(l for l in text.split('\n') if '__show_error__' not in l and 'KITTEN_RUNNING_AS_UI' not in l)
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
