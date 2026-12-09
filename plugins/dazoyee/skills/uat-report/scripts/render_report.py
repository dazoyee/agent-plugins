#!/usr/bin/env python3
"""試験結果 JSON から、画像を埋め込んだ単一 HTML 報告書を生成する。"""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

VALID_RESULTS = {"OK", "NG", "確認対象外"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024
CSS = """\
:root { color-scheme: light dark; --bg: #fff; --fg: #17212b; --panel: #f4f6f8; --line: #ccd3da; --link: #075db5; }
@media (prefers-color-scheme: dark) { :root { --bg: #15191e; --fg: #e7edf3; --panel: #222a32; --line: #46515c; --link: #8fc5ff; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.55 system-ui, sans-serif; overflow-wrap: anywhere; }
main { max-width: 1100px; margin: auto; padding: 1.5rem; }
a { color: var(--link); overflow-wrap: anywhere; }
h1 { font-size: clamp(1.5rem, 4vw, 2.3rem); }
.meta, .case, .evidence { background: var(--panel); border: 1px solid var(--line); padding: 1rem; border-radius: .5rem; margin: 1rem 0; }
dl { display: grid; grid-template-columns: minmax(9rem, 20%) 1fr; gap: .35rem 1rem; }
dt { font-weight: 700; }
dd { margin: 0; overflow-wrap: anywhere; }
.summary { white-space: pre-wrap; }
.outcome { font-size: 2.2rem; font-weight: 800; padding: .65rem 1rem; border: 1px solid var(--line); border-left: .55rem solid #188344; border-radius: .4rem; }
.outcome.ng { border-left-color: #c62828; background: #fff0f0; color: #7a1010; }
@media (prefers-color-scheme: dark) { .outcome.ng { background: #3a1f1f; color: #ffb4ab; } }
.outcome.na { border-left-color: #68727d; }
.case.ok { border-left: .45rem solid #188344; }
.case.ng, .toc-ng { border-left: .45rem solid #c62828; }
.case.na { border-left: .45rem solid #68727d; }
.reason { color: #b42318; font-weight: 700; }
@media (prefers-color-scheme: dark) { .reason { color: #ff8a80; } }
.counts { display: flex; gap: 1rem; flex-wrap: wrap; }
.action-list { padding-left: 1.4rem; }
.action-list li { margin: .5rem 0; }
.toplink { font-size: .8rem; font-weight: 400; }
.visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }
.badge { display: inline-block; padding: .12rem .55rem; border-radius: 1rem; font-weight: 700; background: #68727d; color: white; }
.badge.ok { background: #188344; }
.badge.ng { background: #c62828; }
.badge.na { background: #68727d; }
.table-wrap { overflow-x: auto; max-width: 100%; }
table { border-collapse: collapse; width: 100%; }
thead { background: var(--panel); }
th, td { border: 1px solid var(--line); padding: .55rem; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th[scope="row"], .badge { overflow-wrap: normal; white-space: nowrap; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; overflow: auto; max-height: 24rem; margin: .4rem 0; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
.evidence { background: var(--bg); }
.evidence .evidence { margin-left: 1rem; border-style: dashed; }
.evidence.alert { border-color: #c62828; border-width: 2px; }
@media (prefers-color-scheme: dark) { .evidence.alert { border-color: #ff8a80; } }
img { max-width: 100%; height: auto; }
figure { margin: 1rem 0; }
figcaption { font-size: .9rem; color: var(--fg); }
.warning { border: 2px solid #d97706; background: #fff3cd; color: #5b3700; padding: .8rem; border-radius: .4rem; }
@media (prefers-color-scheme: dark) { .warning { border-color: #a87935; background: #392f20; color: #f3dfb6; } }
@media (max-width: 600px) { main { padding: .75rem; } dl { grid-template-columns: 1fr; gap: .1rem; } dd { margin-bottom: .45rem; } .outcome { font-size: 1.55rem; } th, td { padding: .3rem; } }
@media print {
  :root { color-scheme: light; --bg: #fff; --fg: #000; --panel: #fff; --line: #000; --link: #000; }
  body { background: var(--bg); color: var(--fg); }
  .case, .evidence, .meta { border: 1px solid #000; }
  .badge, .outcome { border: 1px solid #000; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  thead { display: table-header-group; }
  tr, figure, pre { break-inside: avoid; }
  img { max-height: 18rem; width: auto; }
  pre { max-height: none; overflow: visible; }
  .outcome { background: #fff; color: #000; }
  .toplink { display: none; }
  .outcome, .outcome.ng, .outcome.na, .outcome.ok { background: #fff; color: #000; }
  .reason { color: #000; }
  .evidence.alert { border-color: #000; }
  .warning { background: #fff; color: #000; border-color: #000; }
  .case { break-inside: avoid; page-break-inside: avoid; }
  a { color: inherit; }
}
"""
TOP_REQUIRED = ("title", "branch", "commit", "environment", "executedAt", "cases")
CASE_REQUIRED = ("id", "category", "title", "steps", "expected", "actual", "result")

def esc(value: object) -> str:
    """値を HTML テキスト／属性用に安全に変換する。"""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)

def warning(warnings: list[str], message: str) -> None:
    """警告を一覧に追加する。"""
    warnings.append(message)

def value(mapping: object, key: str, default: object = "") -> object:
    """辞書から値を既定値付きで取り出す。"""
    return mapping.get(key, default) if isinstance(mapping, dict) else default

def render_list(items: object, ordered: bool = False) -> str:
    """配列を番号付きまたは通常のリストにする。"""
    if not isinstance(items, list):
        return "<p>—</p>"
    tag = "ol" if ordered else "ul"
    return f"<{tag}>" + "".join(f"<li>{esc(item)}</li>" for item in items) + f"</{tag}>"

def nonempty(item: object) -> bool:
    return item is not None and str(item).strip() != ""

def result_class(result: str) -> str:
    return {"OK": "ok", "NG": "ng", "確認対象外": "na"}.get(result, "")

def screenshot(evidence: dict, data_dir: Path, warnings: list[str], case_id: str) -> str:
    """安全な相対 PNG/JPEG を読み込み、data URL にする。"""
    raw_path = value(evidence, "path")
    path = Path(str(raw_path))
    if path.is_absolute() or ".." in path.parts:
        warning(warnings, f"{case_id}: 画像パスが結果フォルダ外を指すため埋め込みません: {raw_path}")
        return "<p class=\"warning\">画像を埋め込めません（許可されないパス）。</p>"
    try:
        resolved = (data_dir / path).resolve()
        resolved.relative_to(data_dir.resolve())
    except (OSError, ValueError):
        warning(warnings, f"{case_id}: 画像パスが結果フォルダ外を指すため埋め込みません: {raw_path}")
        return "<p class=\"warning\">画像を埋め込めません（許可されないパス）。</p>"
    suffix = resolved.suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        warning(warnings, f"{case_id}: 画像拡張子が許可されていません: {raw_path}")
        return "<p class=\"warning\">画像を埋め込めません（許可されない拡張子）。</p>"
    try:
        size = resolved.stat().st_size
        if size > MAX_IMAGE_BYTES:
            warning(warnings, f"{case_id}: 画像が 10 MB を超えるため埋め込みません: {raw_path}")
            return "<p class=\"warning\">画像を埋め込めません（10 MB 超）。</p>"
        payload = base64.b64encode(resolved.read_bytes()).decode("ascii")
    except (OSError, ValueError):
        warning(warnings, f"{case_id}: 画像が見つからないか読み込めません: {raw_path}")
        return "<p class=\"warning\">画像が見つからないか読み込めません。</p>"
    mime = "image/png" if suffix == ".png" else "image/jpeg"
    caption = esc(value(evidence, "caption"))
    alt = f'{esc(case_id)} のスクリーンショット' + (f' {caption}' if caption else '')
    figcaption = f'<figcaption>{caption}</figcaption>' if caption else ""
    return f'<figure><img src="data:{mime};base64,{payload}" alt="{alt}">{figcaption}</figure>'

def render_evidence(items: object, data_dir: Path, warnings: list[str], case_id: str, failed: bool = False) -> str:
    """エビデンスを type ごとの形式で表示する。"""
    if not isinstance(items, list):
        return "<p>—</p>"
    blocks = []
    for item in items:
        if not isinstance(item, dict):
            continue
        kind = str(value(item, "type"))
        caption = esc(value(item, "caption"))
        if kind == "screenshot":
            blocks.append(screenshot(item, data_dir, warnings, case_id))
        elif kind == "api":
            status = value(item, "status")
            emph = " alert" if failed and str(status).startswith(("4", "5")) else ""
            body = f"<pre tabindex=\"0\">{esc(value(item, 'body'))}</pre>" if nonempty(value(item, "body")) else ""
            blocks.append(
                f'<div class="evidence{emph}"><strong>API</strong>{f"<p>{caption}</p>" if caption else ""}'
                f'<dl>{"".join(f"<dt>{label}</dt><dd>{esc(val)}</dd>" for label, val in (("要求", value(item, "request")), ("HTTP", status)) if nonempty(val))}</dl>'
                f'{body}</div>'
            )
        elif kind == "console":
            errors, server_errors = value(item, "errors"), value(item, "serverErrors")
            emph = " alert" if failed and any(nonempty(v) and str(v).strip() not in {"0", ""} for v in (errors, server_errors)) else ""
            metrics = " / ".join(f"{label}: {esc(val)}" for label, val in (("コンソールエラー", errors), ("5xx", server_errors)) if nonempty(val))
            detail = f"<pre tabindex=\"0\">{esc(value(item, 'detail'))}</pre>" if nonempty(value(item, "detail")) else ""
            blocks.append(
                f'<div class="evidence{emph}"><strong>コンソール</strong>{f"<p>{caption}</p>" if caption else ""}'
                f'{f"<p>{metrics}</p>" if metrics else ""}'
                f'{detail}</div>'
            )
        elif kind in {"log", "text"}:
            label = "ログ" if kind == "log" else "観測"
            text_block = f"<pre tabindex=\"0\">{esc(value(item, 'text'))}</pre>" if nonempty(value(item, "text")) else ""
            blocks.append(
                f'<div class="evidence"><strong>{label}</strong>{f"<p>{caption}</p>" if caption else ""}'
                f'{text_block}</div>'
            )
        else:
            warning(warnings, f"{case_id}: 不明なエビデンスの type です: {kind}")
            blocks.append(f"<div class=\"evidence\"><strong>{esc(kind)}</strong>{f'<p>{caption}</p>' if caption else ''}</div>")
    return "".join(blocks) or "<p>—</p>"

def validate(data: object, warnings: list[str]) -> tuple[dict, list]:
    """必要項目、判定値、識別子、理由、画像を確認する。"""
    if not isinstance(data, dict):
        raise ValueError("JSON の最上位はオブジェクトである必要があります")
    for key in TOP_REQUIRED:
        if key not in data:
            warning(warnings, f"必須キーがありません: {key}")
    cases = data.get("cases", [])
    if not isinstance(cases, list):
        warning(warnings, "cases は配列ではありません")
        cases = []
    if "notes" in data and not isinstance(data["notes"], list):
        warning(warnings, "notes は配列ではありません")
    if not cases:
        warning(warnings, "試験項目がありません")
    seen = set()
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            warning(warnings, f"cases[{index}] はオブジェクトではありません")
            continue
        cid = str(value(case, "id", f"項目{index}"))
        for key in CASE_REQUIRED:
            if key not in case:
                warning(warnings, f"{cid}: 必須キーがありません: {key}")
        if "steps" in case and not isinstance(case["steps"], list):
            warning(warnings, f"{cid}: steps は配列ではありません")
        evidence = case.get("evidence")
        if evidence is not None and not isinstance(evidence, list):
            warning(warnings, f"{cid}: evidence は配列ではありません")
            evidence = []
        for item in evidence or []:
            if not isinstance(item, dict):
                warning(warnings, f"{cid}: evidence の要素がオブジェクトではありません")
            elif item.get("type") == "screenshot" and not item.get("path"):
                warning(warnings, f"{cid}: screenshot に path がありません")
        if cid in seen:
            warning(warnings, f"試験項目 ID が重複しています: {cid}")
        seen.add(cid)
        if str(value(case, "result")) not in VALID_RESULTS:
            warning(warnings, f"{cid}: result が不正です")
        if str(value(case, "result")) in {"NG", "確認対象外"} and not nonempty(value(case, "reason")):
            warning(warnings, f"{cid}: NG／確認対象外の reason が空です")
    return data, cases

def render(data: dict, cases: list, data_dir: Path, warnings: list[str]) -> str:
    """報告書 HTML を組み立てる。"""
    counts = {result: sum(1 for case in cases if isinstance(case, dict) and str(value(case, "result")) == result) for result in VALID_RESULTS}
    issue = value(data, "issue", {})
    issue_url = str(value(issue, "url"))
    try:
        safe_url = urlsplit(issue_url).scheme.lower() in {"http", "https"}
    except ValueError:
        safe_url = False
    issue_text = " ".join(str(x) for x in (value(issue, "number"), value(issue, "title")) if x != "")
    issue_html = f'<a href="{esc(issue_url)}">{esc(issue_text)}</a>' if safe_url else esc(issue_text or issue_url)
    env = value(data, "environment", {})
    meta = [("課題", issue_html), ("ブランチ", esc(value(data, "branch"))), ("コミット", esc(value(data, "commit"))),
            ("比較元", esc(value(data, "base"))), ("接続先", esc(value(env, "url"))),
            ("利用者", esc(", ".join(map(str, value(env, "users", []))) if isinstance(value(env, "users", []), list) else value(env, "users"))),
            ("ブラウザ", esc(value(env, "browser"))), ("実施日時", esc(value(data, "executedAt"))), ("実施者", esc(value(data, "executor")))]
    toc_rows, detail_blocks, actions = [], [], []
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            continue
        cid = str(value(case, "id", f"項目{index}"))
        anchor = "case-" + str(index)
        result = str(value(case, "result"))
        state = result_class(result)
        label = result if result in VALID_RESULTS else "未判定"
        badge = "badge " + (state or "na")
        toc_rows.append(
            f'<tr class="{"toc-ng" if result == "NG" else ""}"><th scope="row"><a href="#{anchor}">{esc(cid)}</a></th>'
            f'<td>{esc(value(case, "category"))}</td><td>{esc(value(case, "title"))}</td>'
            f'<td><span class="{badge}">{esc(label)}</span></td></tr>'
        )
        if result in {"NG", "確認対象外"} or result not in VALID_RESULTS:
            reason_text = value(case, "reason") if nonempty(value(case, "reason")) else ("" if result in VALID_RESULTS else "判定の値が不正")
            reason_html = f"<p>{esc(reason_text)}</p>" if reason_text else ""
            actions.append(f'<li><span class="{badge}">{esc(label)}</span> <a href="#{anchor}">{esc(cid)} — {esc(value(case, "title"))}</a>'
                           f'{reason_html}</li>')
        fields = [("分類", value(case, "category")), ("出典", value(case, "source")),
                  ("操作した利用者", value(case, "user")), ("前提", value(case, "preconditions")),
                  ("期待", value(case, "expected")), ("実際", value(case, "actual"))]
        if result in {"NG", "確認対象外"} and nonempty(value(case, "reason")):
            fields.insert(0, ("理由", f'<span class="reason">{esc(value(case, "reason"))}</span>', True))
        details = "".join(f'<dt>{label}</dt><dd>{content if raw else esc(content)}</dd>'
                          for label, content, *rawflag in fields if nonempty(content)
                          for raw in [bool(rawflag and rawflag[0])])
        steps = value(case, "steps")
        evidence = value(case, "evidence", [])
        rendered_evidence = render_evidence(evidence, data_dir, warnings, cid, result == "NG")
        has_evidence = isinstance(evidence, list) and bool(evidence)
        detail_blocks.append(
            f'<article class="case {state}" id="{anchor}"><h3>{esc(cid)} — {esc(value(case, "title"))} '
            f'<span class="{badge}">{esc(label)}</span></h3>'
            f'<a class="toplink" href="#toc">一覧へ戻る</a><dl>{details}</dl>'
            f'{f"<h4>手順</h4>{render_list(steps, True)}" if isinstance(steps, list) and steps else (f"<h4>手順</h4><p>{esc(steps)}</p>" if nonempty(steps) and not isinstance(steps, list) else "")}'
            f'{f"<h4>エビデンス</h4>{rendered_evidence}" if has_evidence else ""}</article>'
        )
    warning_html = "" if not warnings else '<section class="warning" id="input-warnings"><h2>入力の警告</h2><ul>' + "".join(f"<li>{esc(w)}</li>" for w in warnings) + "</ul></section>"
    raw_notes = value(data, "notes", [])
    notes = f"<p>{esc(raw_notes)}</p>" if isinstance(raw_notes, str) and raw_notes.strip() else render_list(raw_notes)
    metadata = "".join(f"<dt>{label}</dt><dd>{content}</dd>" for label, content in meta if nonempty(content))
    unknown = sum(1 for case in cases if not (isinstance(case, dict) and str(value(case, "result")) in VALID_RESULTS))
    outcome, outcome_state = ("不合格", "ng") if counts["NG"] else (("判定不能", "na") if unknown or not counts["OK"] else ((f"合格（確認対象外 {counts['確認対象外']} 件あり）", "ok") if counts["確認対象外"] else ("合格", "ok")))
    count_html = "".join(f'<span class="badge {cls}">{label}: {counts[result]}</span>' for result, label, cls in (("OK", "OK", "ok"), ("NG", "NG", "ng"), ("確認対象外", "確認対象外", "na")))
    return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(value(data,"title"))}</title><style>{CSS}</style></head><body><main>
<header><h1>{esc(value(data,"title"))}</h1></header>
<section><h2>結論</h2><div class="outcome {outcome_state}" role="status">{outcome}</div>{'<p class="warning-link"><a href="#input-warnings">入力に警告あり（下記）</a></p>' if warnings else ''}<div class="counts">{count_html}</div><p class="summary">{esc(value(data,"summary"))}</p></section>
{f'<section><h2>要対応</h2><ul class="action-list">{"".join(actions)}</ul></section>' if actions else ''}<section><h2>試験情報</h2><dl class="meta">{metadata}</dl></section>{warning_html}
<section id="toc"><h2>試験項目</h2><div class="table-wrap"><table><caption class="visually-hidden">試験項目の一覧</caption><thead><tr><th scope="col">ID</th><th scope="col">分類</th><th scope="col">内容</th><th scope="col">判定</th></tr></thead><tbody>{''.join(toc_rows)}</tbody></table></div></section>
<section><h2>項目ごとの詳細</h2>{''.join(detail_blocks)}</section><section><h2>注意</h2>{notes}</section></main></body></html>'''

def main() -> int:
    """引数を読み、報告書を生成する。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_json", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    source = args.results_json
    output = args.output or source.parent / "report.html"
    try:
        with source.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
        warnings: list[str] = []
        data, cases = validate(data, warnings)
        document = render(data, cases, source.parent.resolve(), warnings)
        with output.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(document)
    except (OSError, json.JSONDecodeError, UnicodeError, ValueError, TypeError, RecursionError) as error:
        print(f"報告書を作成できません: {error}", file=sys.stderr)
        return 2
    for item in warnings:
        print(f"警告: {item}", file=sys.stderr)
    print(output.resolve())
    return 1 if warnings else 0

if __name__ == "__main__":
    raise SystemExit(main())
