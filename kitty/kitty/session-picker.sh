#!/usr/bin/env bash
# Big fzf picker for kitty sessions. Run via: launch --type=overlay --allow-remote-control
# enter = open session, ctrl-d = delete session, esc = cancel
DIR="$HOME/.kitty-sessions"

preview='f={2}; printf "\033[1m%s\033[0m\n\n" "$(basename "$f" .kitty-session)"
awk "/^new_os_window/{print \"\n󰖲  window\"} /^new_tab/{t=\$0; sub(/^new_tab ?/,\"\",t); print \"  \" (t==\"\"?\"tab\":t)} /^cd /{print \"      \" \$0} /^launch/ && !/unserialize/{print \"      ▸ \" \$0}" "$f"'

list() {
  for f in "$DIR"/*.kitty-session; do
    [ -e "$f" ] || continue
    printf '%s\t%s\n' "$(basename "$f" .kitty-session)" "$f"
  done
}

sel=$(list | fzf --delimiter=$'\t' --with-nth=1 \
  --height=100% --layout=reverse --border=rounded --border-label=' kitty sessions ' \
  --prompt='session ❯ ' --pointer='▶' --info=inline-right \
  --preview="$preview" --preview-window='right,60%,border-left' \
  --header='enter open · ctrl-d delete · esc cancel' \
  --bind="ctrl-d:execute-silent(rm -f {2})+reload($(declare -f list); DIR=$DIR; list)") || exit 0

path=$(cut -f2 <<<"$sel")
[ -n "$path" ] || exit 0
# `kitten @ action` re-splits its args like a shell, so quote paths (spaces!)
if ! out=$(kitten @ action goto_session "$(printf '%q' "$path")" 2>&1); then
  printf '\033[31mFailed to open session:\033[0m\n%s\n\nPress enter' "$out"; read -r
fi
