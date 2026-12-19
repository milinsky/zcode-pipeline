#!/bin/sh
# zcode-pipeline SessionStart hook: compact handoff summary + state listing.
# No side effects; every branch exits 0; output goes to the session context.
coord=".ai/state/coordination.md"
summary=""
state_names() {
  names=""
  [ -f ".ai/state.md" ] && names=".ai/state.md"
  for f in .ai/state/*.md; do
    [ -f "$f" ] || continue
    [ "$f" = "$coord" ] && continue
    if [ -n "$names" ]; then
      names="$names $f"
    else
      names="$f"
    fi
  done
}
add_summary() {
  [ -n "$1" ] || return 0
  if [ -n "$summary" ]; then
    summary="$summary
$1"
  else
    summary="$1"
  fi
}
print_summary() {
  if [ -n "$summary" ]; then
    escaped=$(printf '%s\n' "$summary" | awk 'BEGIN { ORS = "" } NR > 1 { print "\\n" } { gsub(/\\/,"\\\\"); gsub(/"/,"\\\""); gsub(/\t/,"\\t"); gsub(/\r/,"\\r"); gsub(/[[:cntrl:]]/,""); print }')
    printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$escaped"
  fi
}
if [ -f "$coord" ]; then
  ok=""
  if [ -r "$coord" ]; then
    current=$(sed -n '/^## Current/,/^## Events/p' "$coord" | sed -n '1,/^## Events/p')
    mode=$(printf '%s\n' "$current" | grep '^\*\*Mode:\*\*')
    if printf '%s\n' "$mode" | grep -q ' active'; then
      work=$(printf '%s\n' "$current" | grep '^\*\*Work:\*\*')
      next=$(printf '%s\n' "$current" | grep '^\*\*Next step:\*\*')
      detail=$(printf '%s\n' "$current" | grep '^\*\*Detail:\*\*')
      if [ -n "$work" ] && [ -n "$next" ] && [ -n "$detail" ]; then
        add_summary "$(printf '[zcode-pipeline] Точка продолжения (coordination state): активная работа — %s; далее — %s; детали — %s.\n' "${work#\*\*Work:\*\* }" "${next#\*\*Next step:\*\* }" "${detail#\*\*Detail:\*\* }")"
        add_summary "$(sed -n '/^## Events/,$p' "$coord" | grep '^- ' | tail -n 2)"
        ok=1
      fi
    elif printf '%s\n' "$mode" | grep -q ' idle'; then
      last=$(printf '%s\n' "$current" | grep '^\*\*Last completed:\*\*')
      if [ -n "$last" ]; then
        value="${last#\*\*Last completed:\*\* }"; value="${value%"${value##*[! ]}"}"; case "$value" in *...) suffix=...;; *) suffix=.;; esac; while [ "${value%.}" != "$value" ]; do value="${value%.}"; done; add_summary "$(printf '[zcode-pipeline] Активной работы нет. Последнее завершённое: %s%s\n' "$value" "$suffix")"
        add_summary "$(sed -n '/^## Events/,$p' "$coord" | grep '^- ' | tail -n 2)"
        ok=1
      fi
    fi
  fi
  if [ -n "$ok" ]; then
    state_names
    if [ -n "$names" ]; then
      add_summary "$(printf '[zcode-pipeline] Прочие state-файлы: %s.\n' "$names")"
    fi
    add_summary "$(echo "[zcode-pipeline] Полная сводка — /pipeline-status; уточни у пользователя, продолжать ли работу по скиллу pipeline.")"
    print_summary
    exit 0
  fi
  add_summary "$(echo "[zcode-pipeline] coordination state нечитаем — показаны только state-файлы.")"
fi
state_names
if [ -n "$names" ]; then
  add_summary "$(echo "[zcode-pipeline] Незавершённая работа конвейера (state/очередь):")"
  add_summary "$(printf '%s\n' "$names")"
  add_summary "$(echo "[zcode-pipeline] Уточни у пользователя, продолжать ли работу по скиллу pipeline; сводка — /pipeline-status.")"
  print_summary
  exit 0
fi
if [ -d ".ai/tasks" ]; then
  hits=$(grep -l -E '^\*\*Статус:\*\* (created|in_progress|implemented|reviewed|tested)' .ai/tasks/*/*.md 2>/dev/null | head -n 3)
  if [ -n "$hits" ]; then
    add_summary "$(echo "[zcode-pipeline] Незакрытые задачи конвейера:")"
    add_summary "$(echo "$hits")"
    add_summary "$(echo "[zcode-pipeline] Уточни у пользователя, продолжать ли работу по скиллу pipeline.")"
  fi
fi
print_summary
exit 0
