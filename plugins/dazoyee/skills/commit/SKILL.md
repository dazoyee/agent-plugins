---
name: commit
description: "変更を Conventional Commits 形式でコミットする。分析→メッセージ生成→ステージング→コミットを一連で実行。トリガー:「コミットして」「変更をコミット」/dazoyee:commit。"
---

# commit

変更を Conventional Commits 形式でコミットしてください。
件名の言語と書き方は既存のコミット履歴に合わせ、無関係な変更は分けてコミットします。
`.env` や鍵などの機密ファイルはコミットしません。

メッセージ: $ARGUMENTS
