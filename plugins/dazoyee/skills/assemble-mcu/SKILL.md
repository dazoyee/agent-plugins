---
name: assemble-mcu
description: "assemble に完全依存し、MCUキャラクター名でチームとメンバーを呼ぶ。トリガー:「MCUチームでやって」「アベンジャーズのキャラ名で分担して」「assembleをMCU風に」。通常の assemble を使う依頼では自動で選ばない。"
---

# assemble-mcu

このスキルは `assemble` の命名ラッパーです。編成・作業分担・権限・確認・検証・報告は、常に [`../assemble/SKILL.md`](../assemble/SKILL.md) を正本として完全に引き継いでください。

## 実行

1. 最初に `${CLAUDE_SKILL_DIR}/../assemble/SKILL.md` を読み、その適用条件と手順に従います。依頼が小さく `assemble` の対象外なら、このスキルも編成を始めません。
2. 新しい依頼ごとに一度、同梱の乱数選出器を実行します。

   ```sh
   python3 "${CLAUDE_SKILL_DIR}/scripts/select_team.py"
   ```

   選出器は `teams.json` のチーム候補から一様に1つ選びます。同じ作業の続行では選出を変えず、独立した次の依頼で選び直します。
3. Python 3 が `python3` という名前で使えない環境では、環境の Python 3 ランチャーか組み込み乱数機能で同じ候補を一様に選びます。乱数手段がない場合は、選べたふりをせずユーザーに制約を伝えます。
4. `teams.json` を読み、選出器が返した `team_id` の `members` から、`assemble` が決めた役割に近いキャラクター名を割り当てます。役割の選択やメンバー数をこのスキル側で固定しません。
5. キャラクター識別用の `name` と、実際に呼びかける `call_name` を区別します。編成表・依頼文・途中報告・最終報告では `call_name` だけを使い、正式名やヒーロー名・コードネーム（`name`）は呼びかけに使いません。チームも `team_call_name` を使います。
6. 複数の作業チームを作る場合も、依頼内で選んだ同じMCUチームの候補を使い、`call_name` は依頼全体で重複させません。

## 命名規則

- 役割名に最も合う候補を選びます。ぴったりの候補がない場合は、同じチーム内で最も近い候補を使います。
- 専門性タグとの対応は次を目安にします。

  | `assemble` の役割 | キャラクターの専門性タグ |
  |---|---|
  | 調査・Web調査 | `research` `intelligence` `analysis` |
  | 設計・計画 | `planning` `leadership` `research` |
  | 実装 | `engineering` `implementation` `operations` |
  | テスト | `testing` `field` `security` |
  | レビュー | `review` `analysis` `security` |
  | 統合 | `integration` `engineering` `analysis` |
  | チームリーダー | `leadership` `planning` `operations` |
  | 報告役 | `reporting` `communication` `support` |

- チーム名のキャラクターはチームの呼び名として扱い、メンバー名には再利用しません。
- 呼びかけには `call_name` のみを使います。たとえば正式な識別名が「トニー・スターク／アイアンマン」でも、呼びかけは「スターク」とし、「アイアンマン」とは呼びません。チーム名も `team_call_name` で示し、ヒーロー名やコードネームで代用しません。
- 同じ依頼内でキャラクター名を使い回しません。候補が尽きた場合は `assemble` の編成を変えず、残りのメンバーには通常の役割名を使います。
- キャラクターの口調・人格を演じたり、能力を実際の作業能力として扱ったりしません。名前は役割との連想に使うだけです。
- MCUの映画上の所属が複数ある人物は `teams.json` の主シリーズに一度だけ置き、別作品での再登場や陣営変更は参考メモとして扱います。

## 元スキルとの境界

このスキルは `assemble` の判断や手順を複製・改変しません。サブエージェントの選定、チーム数、作業ファイル、ブランチ、レビュー、ユーザー確認、報告などはすべて `assemble` に従います。追加するのはMCUチームのランダム選出と、役割に合わせた名前だけです。
