#!/usr/bin/env python3
"""同期対象を限定し、端末固有の認証情報を共有設定へ取り込まない。"""
import json
import pathlib
import sys

live_path, shared_path = map(pathlib.Path, sys.argv[1:])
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
shared_plugins = shared.setdefault("enabledPlugins", {})
for key in list(shared_plugins):
    if key not in ("prism4dev-mac@prism4dev", "prism4dev-win@prism4dev") and key in live.get("enabledPlugins", {}):
        shared_plugins[key] = live["enabledPlugins"][key]
if shared != before:
    shared_path.write_text(json.dumps(shared, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
