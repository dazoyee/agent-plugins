---
name: mini-skill-creator
description: "数行の指示と $ARGUMENTS だけの簡易スキルを、このプラグインに作る。トリガー:「簡易スキルを作って」「このプロンプトをスキルにして」。手順や同梱ファイルが要る本格的なスキルは対象外。"
---

# mini-skill-creator

依頼された用途を、frontmatter（`name`・`description`）と数行の指示、`$ARGUMENTS` だけの SKILL.md にしてください。
指示には何をするかだけを書き、Claude が既に知っていることは書きません。

置き場所と付随する更新は、agent-plugins リポジトリの CONTRIBUTING.md「スキルの追加」に従ってください。
カレントディレクトリが agent-plugins リポジトリでなければ、リポジトリの場所を尋ねます。

用途: $ARGUMENTS
