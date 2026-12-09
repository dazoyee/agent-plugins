# 試験結果の JSON（results.json）

同梱の `scripts/render_report.py` が読む JSON の形式を示す。
文字コードは UTF-8 とする。
画像のパスは `results.json` のあるフォルダからの相対パスとする。
検証で不備が見つかると警告を報告書と標準エラーに出し、報告書は作ったうえで終了コード 1 を返す。
JSON を読めない・最上位がオブジェクトでないなど致命的な不備では、報告書を作らず終了コード 2 を返す。

## 全体

| キー | 型 | 必須 | 内容 |
| --- | --- | --- | --- |
| `title` | 文字列 | ○ | 報告書の題名 |
| `issue` | オブジェクト | | `number`（数値）・`title`・`url`。課題がない場合は省略できる |
| `branch` | 文字列 | ○ | 試験したブランチ名 |
| `commit` | 文字列 | ○ | 試験したコミットの短い ID。未コミットの変更を含めた場合はその旨を付記する |
| `base` | 文字列 | | 比較元のコミット ID |
| `environment` | オブジェクト | ○ | `url`・`users`（文字列配列）・`browser`。該当しない値は省略できる |
| `executedAt` | 文字列 | ○ | 実施日時。ISO 8601 形式で時差を付ける |
| `finishedAt` | 文字列 | | 終了日時。ISO 8601 形式で時差を付ける。実施日時との差を所要時間として表示する |
| `acceptanceCriteria` | 配列 | | 受け入れ条件。各要素は必須の `id`・`text` と任意の `source`（いずれも文字列）を持つ。ID の重複は警告する |
| `scope` | オブジェクト | | `in`（試験範囲）・`out`（対象外）の文字列配列 |
| `deviations` | 文字列の配列 | | 計画からの逸脱・阻害要因 |
| `risks` | 配列 | | 残存リスク。各要素は必須の `risk`、任意の `impact`（`高`／`中`／`小`）・`basis`・`action`（いずれも文字列）を持つ |
| `assessment` | 文字列 | | 所見 |
| `executor` | 文字列 | | 実施者 |
| `summary` | 文字列 | | 結論の補足 |
| `cases` | 配列 | ○ | 試験項目 |
| `notes` | 文字列の配列 | | 注意事項 |

## 試験項目（`cases` の要素）

| キー | 型 | 必須 | 内容 |
| --- | --- | --- | --- |
| `id` | 文字列 | ○ | 重複しない ID。例: `A01`・`D01`・`R01` |
| `category` | 文字列 | ○ | 分類名。例: `受け入れ条件`／`差分`／`デグレ` |
| `title` | 文字列 | ○ | 確認内容の短い説明 |
| `source` | 文字列 | | 出典や変更箇所 |
| `user` | 文字列 | | 操作した利用者 |
| `preconditions` | 文字列 | | 前提の状態 |
| `steps` | 文字列の配列 | ○ | 操作手順 |
| `expected` | 文字列 | ○ | 期待する結果 |
| `actual` | 文字列 | ○ | 観測した結果。確認対象外なら空でもよい |
| `result` | 文字列 | ○ | `OK`／`NG`／`確認対象外` |
| `criteria` | 文字列の配列 | | 確認した受け入れ条件の ID。未定義の ID は警告する |
| `severity` | 文字列 | NG で必須 | `致命的`／`重大`／`軽微`。NG 以外では無視する |
| `reason` | 文字列 | NG・確認対象外で必須 | NG の差、または確認できない理由 |
| `evidence` | 配列 | | エビデンス |

## エビデンス（`evidence` の要素）

どの種類も任意の `caption`（説明）を持てる。

| `type` | キー | 内容 |
| --- | --- | --- |
| `screenshot` | `path` | PNG・JPEG の相対パス。報告書に画像を埋め込む |
| `api` | `request`・`status`・`body` | 要求の要点・HTTP コード・応答の抜粋 |
| `console` | `errors`・`serverErrors`・`detail` | コンソールエラー数・5xx 応答数・必要な詳細 |
| `log` | `text` | 判定に必要なログの抜粋 |
| `text` | `text` | そのほかの観測 |

## 例

```json
{
  "title": "変更機能の UAT",
  "issue": { "number": 123, "title": "機能を追加する", "url": "https://example.invalid/issues/123" },
  "branch": "feature/example",
  "commit": "abc1234",
  "base": "def5678",
  "environment": { "url": "http://localhost:<port>", "users": ["試験利用者"], "browser": "使用したブラウザ" },
  "executedAt": "2026-11-10T14:05:00+09:00",
  "finishedAt": "2026-11-10T15:05:00+09:00",
  "acceptanceCriteria": [
    { "id": "AC1", "text": "主要な操作ができる", "source": "課題" },
    { "id": "AC2", "text": "入力エラーが表示される" }
  ],
  "scope": { "in": ["主要な操作"], "out": ["外部サービス"] },
  "deviations": ["外部サービスへの接続は確認していない"],
  "risks": [{ "risk": "入力エラーが表示されない", "impact": "中", "basis": "D01 が NG", "action": "入力検証を修正する" }],
  "assessment": "入力検証の修正が必要。",
  "executor": "実施者",
  "summary": "受け入れ条件 1 件・差分 1 件・デグレ 1 件を確認した。",
  "cases": [
    {
      "id": "A01",
      "category": "受け入れ条件",
      "title": "主要な操作を確認する",
      "source": "課題の受け入れ条件 1",
      "user": "試験利用者",
      "steps": ["対象画面を開く", "対象の操作を行う"],
      "expected": "仕様に記載された結果になる",
      "actual": "期待どおりの結果を確認した",
      "result": "OK",
      "criteria": ["AC1"],
      "evidence": [
        { "type": "screenshot", "path": "shots/A01-1.png", "caption": "操作後" },
        { "type": "console", "errors": 0, "serverErrors": 0 }
      ]
    },
    {
      "id": "D01",
      "category": "差分",
      "title": "入力境界を確認する",
      "steps": ["境界を超える値を入力する"],
      "expected": "仕様に記載された入力エラーになる",
      "actual": "予期しないサーバーエラーになった",
      "result": "NG",
      "criteria": ["AC2"],
      "severity": "重大",
      "reason": "期待した入力エラーと実際の応答が異なる",
      "evidence": [
        { "type": "api", "request": "POST /api/example 境界超過値", "status": 500, "body": "{\"error\":\"internal\"}" }
      ]
    }
  ],
  "notes": ["共有資源の変更を元の値に戻した"]
}
```
