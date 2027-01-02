#!/bin/bash
# 同期対象は明示した共通設定だけ。認証情報や端末固有の設定は取り込まない。
set -euo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"
source_dir="$(chezmoi source-path)"
config_file="${CODEX_HOME:-$HOME/.codex}/config.toml"
test -f "$config_file" || { echo "Codex の config.toml がありません" >&2; exit 1; }
mkdir -p "$source_dir/.chezmoidata" "$source_dir/dot_codex"
data_tmp="$(mktemp "$source_dir/.chezmoidata/.codex.XXXXXX")"
trap 'rm -f "$data_tmp"' EXIT

# 入力を解析し、許可リスト以外を出力しない。
export CODEX_SYNC_CONFIG="$config_file"
chezmoi execute-template '{{ $c := fromToml (output "cat" (env "CODEX_SYNC_CONFIG")) }}{{ $shared := dict }}{{ range $k := list "model" "model_reasoning_effort" "approvals_reviewer" "sandbox_mode" "approval_policy" "service_tier" }}{{ if hasKey $c $k }}{{ $_ := set $shared $k (index $c $k) }}{{ end }}{{ end }}{{ toToml (dict "codex_shared" $shared) }}' > "$data_tmp"
test -s "$data_tmp"
chmod 644 "$data_tmp"
mv "$data_tmp" "$source_dir/.chezmoidata/codex.toml"
cp "$script_dir/codex-config.modify" "$source_dir/dot_codex/modify_private_config.toml"
agents_file="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
if [ -f "$agents_file" ]; then
  cp "$agents_file" "$source_dir/dot_codex/AGENTS.md"
fi
echo "Codex の共通設定を chezmoi source に反映しました。差分を確認してください。"
