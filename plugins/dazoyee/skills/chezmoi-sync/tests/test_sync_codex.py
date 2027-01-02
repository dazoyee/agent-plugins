import os
import pathlib
import subprocess
import tempfile
import tomllib
import unittest


SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "sync-codex.sh"


class SyncCodexTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = pathlib.Path(self.temp.name)
        self.source = self.home / ".local/share/chezmoi"
        self.source.mkdir(parents=True)
        self.target = self.home / ".codex/config.toml"
        self.target.parent.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "CHEZMOI", "CODEX_"))}
        self.env.update(HOME=self.home.as_posix(), USERPROFILE=str(self.home))

    def tearDown(self):
        self.temp.cleanup()

    def run_command(self, *command):
        result = subprocess.run(command, env=self.env, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_syncs_only_keys_recognized_by_codex(self):
        shared = {"approval_policy": "on-request", "model": "m", "sandbox_mode": "workspace-write"}
        # sandbox と ask_for_approval は Codex が無視する名前なので、端末に残っていても取り込まない。
        ignored = 'sandbox = "read-only"\nask_for_approval = "never"\n[mcp_servers.x]\ncommand = "y"\n'
        text = "".join(f'{key} = "{value}"\n' for key, value in shared.items()) + ignored
        self.target.write_text(text, encoding="utf-8", newline="\n")
        self.run_command("bash", SCRIPT.as_posix())
        data = tomllib.loads((self.source / ".chezmoidata/codex.toml").read_text(encoding="utf-8"))
        self.assertEqual(data, {"codex_shared": shared})
        self.run_command("chezmoi", "apply", "--force", str(self.target))
        self.assertEqual(self.target.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
