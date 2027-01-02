import json
import os
import pathlib
import subprocess
import tempfile
import unittest


SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "sync.sh"
SHARED = {"model": "opus", "language": "Japanese", "env": {}, "enabledPlugins": {}}


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = pathlib.Path(self.temp.name)
        self.source = self.home / ".local/share/chezmoi"
        self.live = self.home / ".claude"
        self.write(self.home / ".config/chezmoi/chezmoi.yaml", "data: {}\n")
        self.shared = self.source / ".chezmoitemplates/claude-settings.json"
        self.write(self.shared, json.dumps(SHARED))
        self.write(self.source / "dot_claude/modify_settings.json", "{}")
        self.write(self.live / "settings.json", json.dumps({"model": "sonnet"}))

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def read_shared(self):
        return json.loads(self.shared.read_text(encoding="utf-8"))

    def run_sync(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "CHEZMOI"))}
        env.update(HOME=self.home.as_posix(), USERPROFILE=str(self.home))
        result = subprocess.run(["bash", SCRIPT.as_posix()], env=env, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_updates_shared_settings_when_managed(self):
        self.run_sync()
        self.assertEqual(self.read_shared()["model"], "sonnet")

    def test_keeps_shared_settings_when_ignored(self):
        self.write(self.source / ".chezmoiignore", ".claude/settings.json\n")
        self.run_sync()
        self.assertEqual(self.read_shared(), SHARED)

    def test_ignored_settings_may_be_missing(self):
        self.write(self.source / ".chezmoiignore", ".claude/settings.json\n")
        (self.live / "settings.json").unlink()
        self.run_sync()
        self.assertEqual(self.read_shared(), SHARED)

    def test_keeps_ignored_rule(self):
        rule = self.source / "dot_claude/rules/codex-delegation.md"
        self.write(rule, "new\n")
        self.write(self.live / "rules/codex-delegation.md", "old\n")
        self.write(self.source / ".chezmoiignore", ".claude/rules/codex-delegation.md\n")
        self.run_sync()
        self.assertEqual(rule.read_text(encoding="utf-8"), "new\n")

    def sync_template_rule(self, live_text):
        rule = self.source / "dot_claude/rules/defacto-standard.md"
        template = rule.with_name(rule.name + ".tmpl")
        text = '{{ if true }}rendered{{ end }}\n'
        self.write(template, text)
        self.write(self.live / "settings.json", json.dumps(SHARED))
        self.write(self.live / "rules/defacto-standard.md", live_text)
        output = self.run_sync()
        self.assertFalse(rule.exists())
        self.assertEqual(template.read_text(encoding="utf-8"), text)
        return output

    def test_reports_changed_template_without_copying(self):
        output = self.sync_template_rule("changed\n")
        self.assertIn("MANUAL (template): rules/defacto-standard.md", output)
        self.assertNotIn("差分なし", output)

    def test_unchanged_template_is_in_sync(self):
        output = self.sync_template_rule("rendered\n")
        self.assertNotIn("MANUAL", output)
        self.assertIn("差分なし", output)

    def sync_work_plugins(self, is_work):
        self.write(self.home / ".config/chezmoi/chezmoi.yaml", f"data:\n  work: {str(is_work).lower()}\n")
        work = self.source / ".chezmoitemplates/claude-settings-work.json"
        self.write(work, json.dumps({"enabledPlugins": {"corp@corp": True}}))
        live = {**SHARED, "enabledPlugins": {"corp@corp": False, "other@other": True}}
        self.write(self.live / "settings.json", json.dumps(live))
        self.run_sync()
        self.assertEqual(self.read_shared(), SHARED)
        return json.loads(work.read_text(encoding="utf-8"))["enabledPlugins"]

    def test_updates_work_plugins_on_work_machine(self):
        self.assertEqual(self.sync_work_plugins(True), {"corp@corp": False})

    def test_keeps_work_plugins_on_private_machine(self):
        self.assertEqual(self.sync_work_plugins(False), {"corp@corp": True})

    def test_copies_managed_rules(self):
        for name in ("delegation.md", "direct-implementation.md", "repository.md"):
            self.write(self.live / "rules" / name, "changed\n")
        self.run_sync()
        for name in ("delegation.md", "direct-implementation.md", "repository.md"):
            copied = self.source / "dot_claude/rules" / name
            self.assertEqual(copied.read_text(encoding="utf-8"), "changed\n", name)

    def test_copies_managed_hooks_and_scripts(self):
        pairs = {
            "hooks/git-fetch-status.mjs": "hooks/executable_git-fetch-status.mjs",
            "scripts/codex-broker-cleanup.ps1": "scripts/codex-broker-cleanup.ps1",
        }
        for live in pairs:
            self.write(self.live / live, "changed\n")
        self.run_sync()
        for live, managed in pairs.items():
            copied = self.source / "dot_claude" / managed
            self.assertEqual(copied.read_text(encoding="utf-8"), "changed\n", live)


if __name__ == "__main__":
    unittest.main()
