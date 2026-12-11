---
name: assemble-mcu
description: "assemble に完全依存し、MCUキャラクター名でチームとメンバーを呼ぶ。トリガー:「MCUチームでやって」「アベンジャーズのキャラ名で分担して」「assembleをMCU風に」。通常の assemble を使う依頼では自動で選ばない。"
---

# assemble-mcu（Codex 用）

最初に `../../skills/assemble-mcu/SKILL.md`（このファイルのディレクトリ基準）を読み、その指示に従ってください。チーム選出時は同梱の `../../skills/assemble-mcu/scripts/select_team.py` を Python 3 で実行し、キャラクター識別名と呼びかけ用の愛称は `../../skills/assemble-mcu/teams.json` から役割に合わせて選びます。実際に呼ぶときは `call_name` だけを使い、正式名やヒーロー名・コードネームを呼びかけに使いません。

本体の組み立て手順は `../../skills/assemble/SKILL.md` が正本です。役割・メンバー数・作業手順などは本体を読み替えず、そのまま継承してください。Claude Code 固有のスキルパス `${CLAUDE_SKILL_DIR}` は、上記の相対パスに置き換えます。サブエージェントの起動・続行には Codex で利用可能なツールを使います。

この変換役は命名の対応だけを定めます。チームを選ぶ乱数スクリプトが実行できない場合は、実行環境にある乱数機能を使います。乱数機能がない場合はランダムに選べたと装わず、その制約を伝えて確認を待ちます。
