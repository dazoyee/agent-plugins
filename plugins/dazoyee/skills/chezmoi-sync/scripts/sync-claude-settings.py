#!/usr/bin/env python3
"""同期対象を限定し、端末固有の認証情報を共有設定へ取り込まない。"""
import json
import pathlib
import sys

live_path, shared_path, *work_paths = map(pathlib.Path, sys.argv[1:])
live = json.loads(live_path.read_text(encoding="utf-8"))
shared = json.loads(shared_path.read_text(encoding="utf-8"))
before = json.loads(json.dumps(shared))
for key in ("model", "modelSettings", "effortLevel", "language", "outputStyle", "autoMemoryEnabled"):
    if key in live:
        shared[key] = live[key]
    else:
        shared.pop(key, None)
shared_env = shared.setdefault("env", {})
live_env = live.get("env", {})
for key in ("CLAUDE_CODE_NO_FLICKER", "CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS", "CLAUDE_CODE_SUBAGENT_MODEL", "FORCE_AUTOUPDATE_PLUGINS"):
    if key in live_env:
        shared_env[key] = live_env[key]
    else:
        shared_env.pop(key, None)
shared_env.pop("CLAUDE_CODE_SUBAGENT_MODEL_FORCE", None)


def sync_plugins(settings):
    plugins = settings.setdefault("enabledPlugins", {})
    for key in list(plugins):
        if key not in ("prism4dev-mac@prism4dev", "prism4dev-win@prism4dev") and key in live.get("enabledPlugins", {}):
            plugins[key] = live["enabledPlugins"][key]


def write_if_changed(path, settings, before):
    if settings != before:
        path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


sync_plugins(shared)
write_if_changed(shared_path, shared, before)
# 仕事用の設定ファイルには、そこに登録済みのプラグインの有効状態だけを書き戻す。
for work_path in work_paths:
    work = json.loads(work_path.read_text(encoding="utf-8"))
    work_before = json.loads(json.dumps(work))
    sync_plugins(work)
    write_if_changed(work_path, work, work_before)
