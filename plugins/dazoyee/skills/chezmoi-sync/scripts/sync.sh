#!/bin/bash
# ~/.claude のコア設定（常時ロード対象のみ）を chezmoi source (dot_claude/) へ手動同期する。
# 自動実行はしない。~/.claude 側の変更が一段落したタイミングで手動実行すること。
set -euo pipefail

SRC="$HOME/.claude"
source_dir="$(chezmoi source-path)"
DST="$source_dir/dot_claude"
settings_base="$source_dir/.chezmoitemplates/claude-settings.json"
if [ ! -f "$settings_base" ] || [ ! -f "$SRC/settings.json" ]; then
  echo "ERROR: Claude の設定または共通設定が見つかりません: $settings_base" >&2
  exit 1
fi
settings_tmp="$(mktemp "${settings_base}.XXXXXX")"
trap 'rm -f "$settings_tmp"' EXIT
cp "$settings_base" "$settings_tmp"
python3 "$(dirname "$0")/sync-claude-settings.py" "$SRC/settings.json" "$settings_tmp"

declare -a PAIRS=(
  "CLAUDE.md:CLAUDE.md"
  "rules/codex-delegation.md:rules/codex-delegation.md"
  "rules/documentation.md:rules/documentation.md"
  "rules/defacto-standard.md:rules/defacto-standard.md"
  "rules/performance.md:rules/performance.md"
  "rules/presentation.md:rules/presentation.md"
  "rules/security.md:rules/security.md"
  "scripts/sync-plans.sh:scripts/sync-plans.sh"
  "hooks/codex-fallback-detect.mjs:hooks/executable_codex-fallback-detect.mjs"
  "hooks/japanese-guard.mjs:hooks/executable_japanese-guard.mjs"
)

changed=0
for pair in "${PAIRS[@]}"; do
  src_rel="${pair%%:*}"
  dst_rel="${pair#*:}"
  src="$SRC/$src_rel"
  dst="$DST/$dst_rel"
  if [ ! -f "$src" ]; then
    echo "SKIP (source missing): $src_rel"
    continue
  fi
  if ! diff -q "$src" "$dst" > /dev/null 2>&1; then
    echo "UPDATE: $src_rel -> $dst_rel"
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    changed=$((changed + 1))
  fi
done

if ! cmp -s "$settings_base" "$settings_tmp"; then
  echo "UPDATE: settings.json（共通項目のみ）"
  cp "$settings_tmp" "$settings_base"
  changed=$((changed + 1))
fi

echo ""
if [ "$changed" -eq 0 ]; then
  echo "差分なし。chezmoi source は最新です。"
else
  echo "$changed 件を更新しました。以下でレビューしてコミットしてください:"
  echo "  git -C ~/.local/share/chezmoi diff -- dot_claude .chezmoitemplates/claude-settings.json"
fi
