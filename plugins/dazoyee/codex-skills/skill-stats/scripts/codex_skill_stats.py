#!/usr/bin/env python3
"""Count Codex skill blocks in saved session transcripts, without writing state."""
import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SKILL_BLOCK = re.compile(r'<skill>\s*<name>([^<]+)</name>.*?</skill>', re.DOTALL)


def period_bounds(value):
    if not value:
        return None, None
    if re.fullmatch(r'[1-9]\d*d', value):
        return (datetime.now(timezone.utc) - timedelta(days=int(value[:-1]))).date(), None
    if re.fullmatch(r'\d{4}-\d{2}', value):
        start = date.fromisoformat(value + '-01')
        return start, date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return date.fromisoformat(value), None


def skill_names(text):
    return {m.group(1).strip() for m in SKILL_BLOCK.finditer(text) if m.group(1).strip()}


def collect(sessions, start=None, end=None):
    counts, last_used = Counter(), {}
    files, errors = 0, 0
    for root in sessions:
        if not root.exists():
            continue
        for path in root.rglob('*.jsonl'):
            files += 1
            seen = set()
            try:
                with path.open(encoding='utf-8') as file:
                    for line in file:
                        try:
                            row = json.loads(line)
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            errors += 1
                            continue
                        if row.get('type') == 'event_msg' and row.get('payload', {}).get('type') == 'task_started':
                            seen.clear()
                        payload = row.get('payload', {})
                        if row.get('type') != 'response_item' or payload.get('type') != 'message' or payload.get('role') != 'user':
                            continue
                        try:
                            day = date.fromisoformat(row.get('timestamp', '')[:10])
                        except ValueError:
                            errors += 1
                            continue
                        if (start and day < start) or (end and day >= end):
                            continue
                        for item in payload.get('content', []):
                            if not isinstance(item, dict) or item.get('type') != 'input_text':
                                continue
                            for name in skill_names(item.get('text', '')) - seen:
                                seen.add(name)
                                counts[name] += 1
                                last_used[name] = max(last_used.get(name, ''), day.isoformat())
            except (OSError, UnicodeDecodeError):
                errors += 1
    return counts, last_used, files, errors


def main():
    parser = argparse.ArgumentParser(description='Codex の保存済みセッションからスキル呼び出しを集計する')
    parser.add_argument('--period', default='', help='期間: 7d, YYYY-MM, YYYY-MM-DD')
    parser.add_argument('--codex-home', type=Path, default=Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex'))
    args = parser.parse_args()
    try:
        start, end = period_bounds(args.period)
    except (ValueError, OverflowError):
        parser.error('期間は 7d、YYYY-MM または YYYY-MM-DD で指定してください')
    roots = [args.codex_home / 'sessions', args.codex_home / 'archived_sessions']
    counts, last_used, files, errors = collect(roots, start, end)
    print('Codex スキル使用統計（保存済みセッションの <skill> 記録）')
    print(f'対象期間: {args.period or "全期間"} | 読み取りファイル: {files} | 読み取りエラー: {errors}')
    print('スキル\t回数\t最終使用日')
    for name, count in sorted(counts.items(), key=lambda entry: (-entry[1], entry[0])):
        print(f'{name}\t{count}\t{last_used[name]}')
    if not counts:
        print('該当する記録はありません。')
    print('注意: 明示的な呼び出しなど記録された <skill> のみ。記録されない自動選択、未保存・削除済みセッションは含まず、未検出は未使用を意味しません。')
    if not files or errors:
        print('保存済みセッションを完全に読み取れなかった可能性があります。', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
