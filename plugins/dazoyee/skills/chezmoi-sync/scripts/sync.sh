#!/bin/bash
# ~/.claude のコア設定（常時ロード対象のみ）を chezmoi source (dot_claude/) へ手動同期する。
# 自動実行はしない。~/.claude 側の変更が一段落したタイミングで手動実行すること。
set -euo pipefail

SRC="$HOME/.claude"
source_dir="$(chezmoi source-path)"
DST="$source_dir/dot_claude"
settings_base="$source_dir/.chezmoitemplates/claude-settings.json"
work_base="$source_dir/.chezmoitemplates/claude-settings-work.json"

# .chezmoiignore で配布対象から外したファイルは共有側と内容が違うのが正しいため、書き戻さない。
ignored="$(chezmoi ignored | tr -d '\r')"
is_ignored() {
  grep -Fxq ".claude/$1" <<< "$ignored"
}

settings_tmp=""
work_tmp=""
trap 'rm -f ${settings_tmp:+"$settings_tmp"} ${work_tmp:+"$work_tmp"}' EXIT
if is_ignored "settings.json"; then
  echo "SKIP (chezmoi ignored): settings.json"
else
  if [ ! -f "$settings_base" ] || [ ! -f "$SRC/settings.json" ]; then
    echo "ERROR: Claude の設定または共通設定が見つかりません: $settings_base" >&2
    exit 1
  fi
  is_work="$(chezmoi execute-template '{{ and (hasKey . "work") .work }}')"
  settings_tmp="$(mktemp "${settings_base}.XXXXXX")"
  cp "$settings_base" "$settings_tmp"
  if [ "$is_work" = "true" ] && [ -f "$work_base" ]; then
    work_tmp="$(mktemp "${work_base}.XXXXXX")"
    cp "$work_base" "$work_tmp"
  fi
  python3 "$(dirname "$0")/sync-claude-settings.py" "$SRC/settings.json" "$settings_tmp" ${work_tmp:+"$work_tmp"}
fi

declare -a PAIRS=(
  "CLAUDE.md:CLAUDE.md"
  "rules/codex-delegation.md:rules/codex-delegation.md"
  "rules/direct-implementation.md:rules/direct-implementation.md"
  "rules/delegation.md:rules/delegation.md"
  "rules/documentation.md:rules/documentation.md"
  "rules/defacto-standard.md:rules/defacto-standard.md"
  "rules/performance.md:rules/performance.md"
  "rules/presentation.md:rules/presentation.md"
  "rules/repository.md:rules/repository.md"
  "rules/security.md:rules/security.md"
  "scripts/sync-plans.sh:scripts/sync-plans.sh"
  "scripts/codex-broker-cleanup.ps1:scripts/codex-broker-cleanup.ps1"
  "hooks/codex-fallback-detect.mjs:hooks/executable_codex-fallback-detect.mjs"
  "hooks/git-fetch-status.mjs:hooks/executable_git-fetch-status.mjs"
  "hooks/japanese-guard.mjs:hooks/executable_japanese-guard.mjs"
)

changed=0
manual=0
for pair in "${PAIRS[@]}"; do
  src_rel="${pair%%:*}"
  dst_rel="${pair#*:}"
  src="$SRC/$src_rel"
  dst="$DST/$dst_rel"
  if is_ignored "$src_rel"; then
    echo "SKIP (chezmoi ignored): $src_rel"
    continue
  fi
  if [ ! -f "$src" ]; then
    echo "SKIP (source missing): $src_rel"
    continue
  fi
  # テンプレートは展開後の内容で上書きできず、同名の通常ファイルを並べると chezmoi がエラーになる。
  if [ -f "$dst.tmpl" ]; then
    if ! chezmoi cat "$src" | diff -q "$src" - > /dev/null 2>&1; then
      echo "MANUAL (template): $src_rel の差分は $dst_rel.tmpl を直接編集して反映してください"
      manual=$((manual + 1))
    fi
    continue
  fi
  if ! diff -q "$src" "$dst" > /dev/null 2>&1; then
    echo "UPDATE: $src_rel -> $dst_rel"
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    changed=$((changed + 1))
  fi
done

if [ -n "$settings_tmp" ] && ! cmp -s "$settings_base" "$settings_tmp"; then
  echo "UPDATE: settings.json（共通項目のみ）"
  cp "$settings_tmp" "$settings_base"
  changed=$((changed + 1))
fi

if [ -n "$work_tmp" ] && ! cmp -s "$work_base" "$work_tmp"; then
  echo "UPDATE: settings.json（仕事用プラグインの有効状態）"
  cp "$work_tmp" "$work_base"
  changed=$((changed + 1))
fi

echo ""
if [ "$manual" -gt 0 ]; then
  echo "$manual 件はテンプレートのため同期していません。"
fi
if [ "$changed" -eq 0 ] && [ "$manual" -eq 0 ]; then
  echo "差分なし。chezmoi source は最新です。"
elif [ "$changed" -gt 0 ]; then
  echo "$changed 件を更新しました。以下でレビューしてコミットしてください:"
  echo "  git -C ~/.local/share/chezmoi diff -- dot_claude .chezmoitemplates"
fi
