"""Kitty global watcher: continuously snapshot all OS windows/tabs/windows
to ~/.kitty-sessions/last-autosave.kitty-session so `startup_session` can restore
them after a reboot or crash."""
import json
import os
import shlex
from typing import Any

from kitty.boss import Boss
from kitty.window import Window

SESSION = os.path.expanduser('~/.kitty-sessions/last-autosave.kitty-session')
DELAY = 6.0  # debounce seconds; long enough that closing kitty never overwrites the last good snapshot
_pending = False


def _is_plain_launch(boss: Boss) -> bool:
    # Instances started for a specific command (e.g. waybar's `kitty -e nmtui`)
    # or a custom --class/--session must never overwrite the saved main layout.
    a = boss.args
    return not (a.args or a.session or (a.cls and a.cls != 'kitty'))


# coding agents: how to make them pick up where they left off (per working dir)
def _resume_cmd(cmd: list[str]) -> list[str]:
    exe = os.path.basename(cmd[0])
    rest = cmd[1:]
    if exe in ('claude', 'claude-code'):
        if not any(a in ('-c', '--continue', '-r', '--resume') for a in rest):
            return cmd + ['--continue']
    elif exe == 'codex':
        if 'resume' not in rest:
            return [cmd[0], 'resume', '--last'] + rest
    elif exe == 'opencode':
        if not any(a in ('-c', '--continue', '-s', '--session') for a in rest):
            return cmd + ['--continue']
    elif exe == 'aider':
        if '--restore-chat-history' not in rest:
            return cmd + ['--restore-chat-history']
    return cmd


def _fix_cmd(cmd: list[str]) -> list[str]:
    # An agent's MCP server child can be what kitty sees as the foreground
    # process; the window is really the agent that spawned it.
    if any('mcp-server' in a for a in cmd):
        cmd = ['claude']
    return _resume_cmd(cmd)


_UD = 'kitty-unserialize-data='


def _add_resume(line: str) -> str:
    if not line.startswith('launch '):
        return line
    try:
        toks = shlex.split(line)[1:]
    except ValueError:
        return line
    changed = False
    # 1) command kitty stored for shell-integration restart (the usual case)
    for n, t in enumerate(toks):
        if not t.startswith(_UD):
            continue
        try:
            data = json.loads(t[len(_UD):])
        except ValueError:
            continue
        cmd = data.get('cmd_at_shell_startup')
        if not cmd:
            continue
        as_str = isinstance(cmd, str)
        try:
            parts = shlex.split(cmd) if as_str else list(cmd)
        except ValueError:
            continue
        new = _fix_cmd(parts)
        if new != parts:
            data['cmd_at_shell_startup'] = shlex.join(new) if as_str else new
            toks[n] = _UD + json.dumps(data)
            changed = True
    # 2) command given directly on the launch line
    i = 0
    while i < len(toks) and (toks[i].startswith('--') or toks[i].startswith(_UD)):
        i += 1
    cmd = toks[i:]
    if cmd:
        new = _fix_cmd(cmd)
        if new != cmd:
            toks[i:] = new
            changed = True
    return 'launch ' + shlex.join(toks) if changed else line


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
    text = '\n'.join(_add_resume(l) for l in text.split('\n'))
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


def on_title_change(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_cmd_startstop(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)


def on_tab_bar_dirty(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    _schedule(boss)
