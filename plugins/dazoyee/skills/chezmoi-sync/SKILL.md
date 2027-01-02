---
name: chezmoi-sync
description: "~/.claude のコア設定または ~/.codex の共通設定を chezmoi source へ手動同期する。トリガー:「chezmoiを同期して」「Codexの設定をchezmoiに反映して」「dot_claudeを最新化して」。"
---

# chezmoi-sync

`~/.claude` のコア設定（chezmoiが多マシン配布用に管理しているファイル）を
`~/.local/share/chezmoi/dot_claude/` へ同期する。対象は `scripts/sync.sh` の
`PAIRS` 配列が一次情報。

## 対象ファイル

| ~/.claude 側 | chezmoi側 (dot_claude/) |
|---|---|
| `CLAUDE.md` | `CLAUDE.md` |
| `settings.json` の共通項目 | `.chezmoitemplates/claude-settings.json` |
| `settings.json` の仕事用プラグインの有効状態（`.work` が true の端末だけ） | `.chezmoitemplates/claude-settings-work.json` |
| `rules/codex-delegation.md` | `rules/codex-delegation.md` |
| `rules/direct-implementation.md` | `rules/direct-implementation.md` |
| `rules/delegation.md` | `rules/delegation.md` |
| `rules/documentation.md` | `rules/documentation.md` |
| `rules/defacto-standard.md` | `rules/defacto-standard.md` |
| `rules/performance.md` | `rules/performance.md` |
| `rules/presentation.md` | `rules/presentation.md` |
| `rules/repository.md` | `rules/repository.md` |
| `rules/security.md` | `rules/security.md` |
| `scripts/sync-plans.sh` | `scripts/sync-plans.sh` |
| `scripts/codex-broker-cleanup.ps1` | `scripts/codex-broker-cleanup.ps1` |
| `hooks/codex-fallback-detect.mjs` | `hooks/executable_codex-fallback-detect.mjs` |
| `hooks/git-fetch-status.mjs` | `hooks/executable_git-fetch-status.mjs` |
| `hooks/japanese-guard.mjs` | `hooks/executable_japanese-guard.mjs` |

スキル・アーカイブ・セッションデータ等は対象外（chezmoi側では管理しない）。
`.chezmoiignore` でその端末の配布対象から外したファイル（`chezmoi ignored` に載るもの）は同期しない。端末固有の内容で共有側を上書きしないためである。
chezmoi 側が `.tmpl` のファイル（例: `rules/defacto-standard.md.tmpl`）も自動では同期しない。展開後の内容で条件分岐を失わないためである。差分があれば `MANUAL (template)` と表示する。
Claude の設定同期はモデル・表示・言語・選択された環境変数・登録済みプラグインの有効状態に限定する。フックなどその他の設定は chezmoi source を直接編集する。端末固有の環境変数と Prism の OS 別設定は同期しない。

## Codex の共通設定

`bash "${CLAUDE_SKILL_DIR}/scripts/sync-codex.sh"` で `~/.codex/config.toml` の
`model`、`model_reasoning_effort`、`approvals_reviewer`、`sandbox_mode`、
`approval_policy`、`service_tier` だけを chezmoi の `.chezmoidata/codex.toml` に同期する。
`dot_codex/modify_private_config.toml` は適用先の設定にこれらの項目をマージする。
`~/.codex/AGENTS.md` が存在する場合は `dot_codex/AGENTS.md` に同期する。
認証情報、MCP、プロジェクト、プラグイン、端末固有の設定やセッションデータは同期しない。
適用時は既存のコメントと書式を保持し、共有項目だけを更新する。安全に更新できない形式はエラーとして扱う。

Codex の同期を依頼されたときは上記を実行し、`git -C "$(chezmoi source-path)" diff -- .chezmoidata/codex.toml dot_codex` と未追跡ファイルを確認する。Claude 側の同期は別途依頼された場合のみ行う。Codex の同期だけなら、以下の Claude 用手順は実行しない。

## 手順

1. `bash "${CLAUDE_SKILL_DIR}/scripts/sync.sh"` を実行し、差分があるファイルを `dot_claude/` へコピーする
2. 更新があった場合、`git -C ~/.local/share/chezmoi diff -- dot_claude .chezmoitemplates` で差分を表示する
3. 差分をConventional Commits形式で要約し、対象ファイルを選んでコミットする（push はしない）
4. `MANUAL (template)` と表示されたファイルは、`chezmoi diff <~/.claude 側のパス>` で差分を確認し、条件分岐を残したまま `.tmpl` を直接編集する
5. 差分がなければ「同期済み」とだけ報告して終了する

## 注意

- push は行わない（ローカルコミットまで）
- 自動実行の仕組み（hook等）には組み込まない。必ず明示的な呼び出しでのみ動作する
- 対象ファイル一覧を変更した場合は `scripts/sync.sh` の `PAIRS` 配列も合わせて更新する
