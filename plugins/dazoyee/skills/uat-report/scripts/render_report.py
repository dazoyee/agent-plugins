#!/usr/bin/env python3
"""試験結果 JSON から、画像を埋め込んだ単一 HTML 報告書を生成する。"""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

VALID_RESULTS = {"OK", "NG", "確認対象外"}
SEVERITIES = ("致命的", "重大", "軽微")
MAX_IMAGE_BYTES = 10 * 1024 * 1024
CSS = """\
:root { color-scheme: light; --bg: #fff; --fg: #17212b; --panel: #f4f6f8; --line: #ccd3da; --link: #075db5; --danger: #b42318; --ng-bg: #fff0f0; --ng-fg: #7a1010; --warn-bg: #fff3cd; --warn-fg: #5b3700; --warn-line: #d97706; }
:root[data-theme=dark] { color-scheme: dark; --bg: #15191e; --fg: #e7edf3; --panel: #222a32; --line: #46515c; --link: #8fc5ff; --danger: #ff8a80; --ng-bg: #3a1f1f; --ng-fg: #ffb4ab; --warn-bg: #392f20; --warn-fg: #f3dfb6; --warn-line: #a87935; }
@media (prefers-color-scheme: dark) { :root:not([data-theme=light]) { color-scheme: dark; --bg: #15191e; --fg: #e7edf3; --panel: #222a32; --line: #46515c; --link: #8fc5ff; --danger: #ff8a80; --ng-bg: #3a1f1f; --ng-fg: #ffb4ab; --warn-bg: #392f20; --warn-fg: #f3dfb6; --warn-line: #a87935; } }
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
.outcome.ng { border-left-color: #c62828; background: var(--ng-bg); color: var(--ng-fg); }
.outcome.na { border-left-color: #68727d; }
.case.ok { border-left: .45rem solid #188344; }
.case.ng, .toc-ng { border-left: .45rem solid #c62828; }
.case.na { border-left: .45rem solid #68727d; }
.reason { color: var(--danger); font-weight: 700; }
.header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
.theme button { min-height: 44px; min-width: 44px; background: var(--panel); color: var(--fg); border: 1px solid var(--line); cursor: pointer; }
.theme button[aria-pressed=true] { outline: 2px solid var(--link); outline-offset: -3px; font-weight: 700; }
.dashboard, .scope-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: .75rem; margin: 1rem 0; }
.tile, .scope-box { background: var(--panel); border: 1px solid var(--line); border-radius: .5rem; padding: .8rem; }
.tile strong { display: block; font-size: 1.3rem; }
.bar { display: flex; height: 1.2rem; background: var(--panel); overflow: hidden; }
.bar .ok { background: #188344; } .bar .ng { background: #c62828; } .bar .na { background: #68727d; }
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
.evidence.alert { border-color: var(--danger); border-width: 2px; }
img { max-width: 100%; height: auto; }
figure { margin: 1rem 0; }
figcaption { font-size: .9rem; color: var(--fg); }
.warning { border: 2px solid var(--warn-line); background: var(--warn-bg); color: var(--warn-fg); padding: .8rem; border-radius: .4rem; }
@media (max-width: 599px) { main { padding: .75rem; } dl, .dashboard, .scope-grid { grid-template-columns: 1fr; gap: .1rem; } dd { margin-bottom: .45rem; } .outcome { font-size: 1.55rem; } th, td { padding: .3rem; } }
@media print {
  :root, :root[data-theme] { color-scheme: light; --bg: #fff; --fg: #000; --panel: #fff; --line: #000; --link: #000; --danger: #000; --ng-bg: #fff; --ng-fg: #000; --warn-bg: #fff; --warn-fg: #000; --warn-line: #000; }
  body { background: var(--bg); color: var(--fg); }
  .case, .evidence, .meta { border: 1px solid #000; }
  .badge, .outcome { border: 1px solid #000; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  thead { display: table-header-group; }
  tr, figure, pre { break-inside: avoid; }
  img { max-height: 18rem; width: auto; }
  pre { max-height: none; overflow: visible; }
  .outcome { background: #fff; color: #000; }
  .toplink, .theme { display: none; }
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

def duration(data: dict, warnings: list[str]) -> str:
    if "finishedAt" not in data:
        return ""
    try:
        start = datetime.fromisoformat(data.get("executedAt"))
        end = datetime.fromisoformat(data["finishedAt"])
        if start.utcoffset() is None or end.utcoffset() is None or end < start:
            raise ValueError
        seconds = (end - start).total_seconds()
        return f"{seconds / 3600:.1f} 時間" if seconds >= 3600 else f"{seconds / 60:.1f} 分"
    except (ValueError, TypeError, OverflowError):
        warning(warnings, "実施日時または終了日時を解釈できないか、終了日時が開始前です")
        return ""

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
    criteria = data.get("acceptanceCriteria", [])
    if not isinstance(criteria, list):
        warning(warnings, "acceptanceCriteria は配列ではありません")
        criteria = []
    criterion_ids = set()
    for item in criteria:
        if not isinstance(item, dict):
            warning(warnings, "acceptanceCriteria の要素がオブジェクトではありません")
            continue
        for key in ("id", "text"):
            if not isinstance(item.get(key), str) or not nonempty(item.get(key)):
                warning(warnings, f"受け入れ条件の {key} がありませんか文字列ではありません")
        cid = str(value(item, "id"))
        if cid in criterion_ids:
            warning(warnings, f"受け入れ条件 ID が重複しています: {cid}")
        criterion_ids.add(cid)
    for key in ("deviations", "risks"):
        if key in data and not isinstance(data[key], list):
            warning(warnings, f"{key} は配列ではありません")
    if "scope" in data and not isinstance(data["scope"], dict):
        warning(warnings, "scope はオブジェクトではありません")
    for risk in data.get("risks", []) if isinstance(data.get("risks", []), list) else []:
        if not isinstance(risk, dict) or not isinstance(risk.get("risk"), str) or not nonempty(risk.get("risk")):
            warning(warnings, "リスクの risk がありませんか文字列ではありません")
        if isinstance(risk, dict) and "impact" in risk and risk["impact"] not in ("高", "中", "小"):
            warning(warnings, "リスクの impact が不正です")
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
        if str(value(case, "result")) == "NG" and value(case, "severity") not in SEVERITIES:
            warning(warnings, f"{cid}: NG の severity がないか不正です")
        refs = value(case, "criteria", [])
        if not isinstance(refs, list):
            warning(warnings, f"{cid}: criteria は配列ではありません")
        else:
            for ref in refs:
                if not isinstance(ref, str) or ref not in criterion_ids:
                    warning(warnings, f"{cid}: 未定義の受け入れ条件 ID です: {ref}")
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
    elapsed = duration(data, warnings)
    dates = str(value(data, "executedAt")) + (" 〜 " + str(value(data, "finishedAt")) if "finishedAt" in data else "")
    meta = [("課題", issue_html), ("ブランチ", esc(value(data, "branch"))), ("コミット", esc(value(data, "commit"))),
            ("比較元", esc(value(data, "base"))), ("接続先", esc(value(env, "url"))),
            ("利用者", esc(", ".join(map(str, value(env, "users", []))) if isinstance(value(env, "users", []), list) else value(env, "users"))),
            ("ブラウザ", esc(value(env, "browser"))), ("実施日時", esc(dates)), ("実施者", esc(value(data, "executor")))]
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
        severity = str(value(case, "severity")) if result == "NG" and value(case, "severity") in SEVERITIES else ("未指定" if result == "NG" else "")
        severity_html = f'<span class="reason">重大度: {esc(severity)}</span>' if severity else ""
        refs = value(case, "criteria", [])
        refs_text = "、".join(map(str, refs)) if isinstance(refs, list) and refs else "—"
        toc_rows.append(
            f'<tr class="{"toc-ng" if result == "NG" else ""}"><th scope="row"><a href="#{anchor}">{esc(cid)}</a></th>'
            f'<td>{esc(value(case, "category"))}</td><td>{esc(value(case, "title"))}</td>'
            f'<td><span class="{badge}">{esc(label)}</span></td><td>{esc(refs_text)}</td><td>{severity_html or "—"}</td></tr>'
        )
        if result in {"NG", "確認対象外"} or result not in VALID_RESULTS:
            reason_text = value(case, "reason") if nonempty(value(case, "reason")) else ("" if result in VALID_RESULTS else "判定の値が不正")
            reason_html = f"<p>{esc(reason_text)}</p>" if reason_text else ""
            priority = (SEVERITIES.index(severity) if severity in SEVERITIES else 3) if result == "NG" else (4 if result == "確認対象外" else 5)
            actions.append((priority, f'<li><span class="{badge}">{esc(label)}</span> {severity_html} <a href="#{anchor}">{esc(cid)} — {esc(value(case, "title"))}</a>'
                           f'{reason_html}</li>'))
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
            f'<span class="{badge}">{esc(label)}</span> {severity_html}</h3>'
            f'<a class="toplink" href="#toc">一覧へ戻る</a><dl>{details}</dl>'
            f'{f"<h4>手順</h4>{render_list(steps, True)}" if isinstance(steps, list) and steps else (f"<h4>手順</h4><p>{esc(steps)}</p>" if nonempty(steps) and not isinstance(steps, list) else "")}'
            f'{f"<h4>エビデンス</h4>{rendered_evidence}" if has_evidence else ""}</article>'
        )
    criteria = data.get("acceptanceCriteria", [])
    criteria = criteria if isinstance(criteria, list) else []
    trace_rows, unconfirmed = [], 0
    for criterion in criteria:
        if not isinstance(criterion, dict):
            continue
        cid = value(criterion, "id")
        linked = [(i, case) for i, case in enumerate(cases, 1) if isinstance(case, dict) and isinstance(value(case, "criteria", []), list) and cid in value(case, "criteria", [])]
        if not linked:
            status = "未確認"
            unconfirmed += 1
        elif any(value(case, "result") == "NG" for _, case in linked):
            status = "NG"
        elif all(value(case, "result") == "OK" for _, case in linked):
            status = "OK"
        else:
            status = "一部未確認"
        links = "、".join(f'<a href="#case-{i}"><span class="badge {result_class(str(value(case, "result"))) or "na"}">{esc(value(case, "id"))} ({esc(str(value(case, "result")) if str(value(case, "result")) in VALID_RESULTS else "未判定")})</span></a>' for i, case in linked) or "—"
        source = f'<br>出典: {esc(value(criterion, "source"))}' if nonempty(value(criterion, "source")) else ""
        trace_rows.append(f'<tr><th scope="row">{esc(cid)}</th><td>{esc(value(criterion, "text"))}{source}</td><td>{links}</td><td class="{"reason" if status == "未確認" else ""}">{esc(status)}</td></tr>')
    trace = f'<section><h2>受け入れ条件の追跡</h2><div class="table-wrap"><table><thead><tr><th>条件 ID</th><th>内容</th><th>試験項目</th><th>状態</th></tr></thead><tbody>{"".join(trace_rows)}</tbody></table></div></section>' if "acceptanceCriteria" in data else ""
    scope = value(data, "scope", {})
    boxes = "".join(f'<div class="scope-box"><h3>{label}</h3>{render_list(items)}</div>' for label, items in (("範囲", value(scope, "in")), ("対象外", value(scope, "out")), ("計画からの逸脱・阻害要因", value(data, "deviations"))))
    scope_html = f'<section><h2>試験範囲と逸脱</h2><div class="scope-grid">{boxes}</div></section>' if "scope" in data or "deviations" in data else ""
    risks = value(data, "risks", [])
    risk_rows = "".join('<tr>' + ''.join(f'<td>{esc(value(risk, key))}</td>' for key in ("risk", "impact", "basis", "action")) + '</tr>' for risk in risks if isinstance(risk, dict)) if isinstance(risks, list) else ""
    risk_table = f'<div class="table-wrap"><table><thead><tr><th>リスク</th><th>影響</th><th>根拠</th><th>対応案</th></tr></thead><tbody>{risk_rows}</tbody></table></div>' if "risks" in data else ""
    assessment = f'<p class="summary">{esc(value(data, "assessment"))}</p>' if "assessment" in data else ""
    risks_html = f'<section><h2>残存リスクと所見</h2>{risk_table}{assessment}<p>リリースの判断はこの報告をもとに人が行う。</p></section>' if "risks" in data or "assessment" in data else ""
    warning_html = "" if not warnings else '<section class="warning" id="input-warnings"><h2>入力の警告</h2><ul>' + "".join(f"<li>{esc(w)}</li>" for w in warnings) + "</ul></section>"
    raw_notes = value(data, "notes", [])
    notes = f"<p>{esc(raw_notes)}</p>" if isinstance(raw_notes, str) and raw_notes.strip() else render_list(raw_notes)
    metadata = "".join(f"<dt>{label}</dt><dd>{content}</dd>" for label, content in meta if nonempty(content))
    unknown = sum(1 for case in cases if not (isinstance(case, dict) and str(value(case, "result")) in VALID_RESULTS))
    outcome, outcome_state = ("不合格", "ng") if counts["NG"] else (("判定不能", "na") if unknown or not counts["OK"] else ((f"合格（確認対象外 {counts['確認対象外']} 件あり）", "ok") if counts["確認対象外"] else ("合格", "ok")))
    if outcome_state == "ok" and unconfirmed:
        outcome += f"（未確認の条件 {unconfirmed} 件あり）"
    count_html = "".join(f'<span class="badge {cls}">{label}: {counts[result]}</span>' for result, label, cls in (("OK", "OK", "ok"), ("NG", "NG", "ng"), ("確認対象外", "確認対象外", "na")))
    total = len(cases)
    judged = counts["OK"] + counts["NG"]
    rate = lambda numerator, denominator: f"{100 * numerator / denominator:.1f}%" if denominator else "—"
    bar = "".join(f'<div class="{cls}" style="width:{100 * counts[result] / total if total else 0:.4f}%"></div>' for result, cls in (("OK", "ok"), ("NG", "ng"), ("確認対象外", "na")))
    severity_counts = "、".join(f'{level}: {sum(1 for case in cases if isinstance(case, dict) and value(case, "result") == "NG" and (value(case, "severity") == level if level != "未指定" else value(case, "severity") not in SEVERITIES))}' for level in (*SEVERITIES, "未指定"))
    elapsed_tile = f'<div class="tile">所要時間<strong>{esc(elapsed)}</strong></div>' if elapsed else ""
    tiles = f'<div class="dashboard"><div class="tile">合格率<strong>{rate(counts["OK"], judged)}</strong></div><div class="tile">実施率<strong>{rate(judged, total)}</strong></div><div class="tile">NG 件数<strong>{counts["NG"]}</strong>{severity_counts}</div>{elapsed_tile}</div>'
    theme_script = """<script>(() => { const buttons = document.querySelectorAll('[data-theme-choice]'); function setTheme(theme) { if (!['auto','light','dark'].includes(theme)) theme = 'auto'; document.documentElement.dataset.theme = theme; buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.themeChoice === theme))); try { localStorage.setItem('uat-report-theme', theme); } catch (_) {} } let theme = 'auto'; try { theme = localStorage.getItem('uat-report-theme') || 'auto'; } catch (_) {} setTheme(theme); buttons.forEach(button => button.addEventListener('click', () => setTheme(button.dataset.themeChoice))); })();</script>"""
    return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(value(data,"title"))}</title><style>{CSS}</style></head><body><main>
<header class="header"><h1>{esc(value(data,"title"))}</h1><div class="theme" role="group" aria-label="表示テーマ"><button type="button" data-theme-choice="auto" aria-pressed="true">自動</button><button type="button" data-theme-choice="light" aria-pressed="false">ライト</button><button type="button" data-theme-choice="dark" aria-pressed="false">ダーク</button></div></header>
<section><h2>結論</h2><div class="outcome {outcome_state}" role="status">{esc(outcome)}</div>{'<p class="warning-link"><a href="#input-warnings">入力に警告あり（下記）</a></p>' if warnings else ''}<div class="bar" aria-hidden="true">{bar}</div><div class="counts">{count_html}</div>{tiles}<p class="summary">{esc(value(data,"summary"))}</p></section>
{f'<section><h2>要対応</h2><ul class="action-list">{"".join(item for _, item in sorted(actions, key=lambda action: action[0]))}</ul></section>' if actions else ''}{trace}{scope_html}{risks_html}<section><h2>試験情報</h2><dl class="meta">{metadata}</dl></section>{warning_html}
<section id="toc"><h2>試験項目一覧</h2><div class="table-wrap"><table><caption class="visually-hidden">試験項目の一覧</caption><thead><tr><th scope="col">ID</th><th scope="col">分類</th><th scope="col">内容</th><th scope="col">判定</th><th scope="col">条件</th><th scope="col">重大度</th></tr></thead><tbody>{''.join(toc_rows)}</tbody></table></div></section>
<section><h2>項目ごとの詳細</h2>{''.join(detail_blocks)}</section><section><h2>注意</h2>{notes}</section></main>{theme_script}</body></html>'''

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
