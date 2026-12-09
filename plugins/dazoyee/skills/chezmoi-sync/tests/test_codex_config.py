import pathlib
import subprocess
import tempfile
import unittest


TEMPLATE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "codex-config.modify"


class CodexConfigTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.temp.name)
        self.source = root / "source"
        self.dest = root / "home"
        (self.source / ".chezmoidata").mkdir(parents=True)
        (self.source / "dot_codex").mkdir()
        (self.dest / ".codex").mkdir(parents=True)
        (self.source / "dot_codex/modify_private_config.toml").write_bytes(TEMPLATE.read_bytes())
        self.data = self.source / ".chezmoidata/codex.toml"
        self.target = self.dest / ".codex/config.toml"
        self.command = [
            "chezmoi", "--config", str(root / "chezmoi.toml"),
            "--persistent-state", str(root / "state"), "--source", str(self.source),
            "--destination", str(self.dest),
        ]

    def tearDown(self):
        self.temp.cleanup()

    def render(self, original, shared):
        self.data.write_text("[codex_shared]\n" + shared, encoding="utf-8")
        self.target.write_bytes(original)
        return subprocess.run(self.command + ["cat", str(self.target)], capture_output=True)

    def test_unchanged_file_is_byte_identical(self):
        original = b'# header\r\nmodel = \'same\'  # comment\r\n[other]\r\nvalue = "x"\r\n'
        result = self.render(original, 'model = "same"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, original)

    def test_unchanged_file_with_nan_is_byte_identical(self):
        original = b'model = "same"\n[other]\nratio = nan # keep\n'
        result = self.render(original, 'model = "same"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, original)

    def test_updates_only_root_value_and_preserves_comments(self):
        original = b'# header\n"model"  = \'old\'  # inline\n[other]\nmodel = "nested"\n'
        result = self.render(original, 'model = "new"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, original.replace(b"'old'", b"'new'"))

    def test_adds_missing_setting_before_tables(self):
        original = b'# comment\r\n[other]\r\nmodel = "nested"\r\n'
        result = self.render(original, 'model = "new"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'model = "new"\r\n' + original)

    def test_changed_multiline_value_is_rejected(self):
        original = b'model = """old\nvalue"""\n[other]\nmodel = "nested"\n'
        result = self.render(original, 'model = "new"\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.target.read_bytes(), original)

    def test_false_match_inside_multiline_string_is_rejected(self):
        original = b'note = """\nmodel = "decoy"\n"""\nmodel = "old"\n'
        result = self.render(original, 'model = "new"\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.target.read_bytes(), original)

    def test_empty_target_and_unusual_values(self):
        result = self.render(b'', 'model = "a$b\\n\\\"c"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'model = "a$b\\n\\\"c"\n')

    def test_single_quote_falls_back_when_value_contains_quote(self):
        result = self.render(b"model = 'old'  # keep\n", 'model = "new\'s"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'model = "new\'s"  # keep\n')

    def test_non_string_shared_value_is_rejected(self):
        result = self.render(b'model = "old"\n', 'model = 12\n')
        self.assertNotEqual(result.returncode, 0)

    def test_crlf_and_comments_survive_apply_and_reapply(self):
        original = b'# heading\r\nmodel = "old" # keep\r\n[other]\r\nkey = "x"\r\n'
        self.data.write_text('[codex_shared]\nmodel = "new"\n', encoding="utf-8")
        self.target.write_bytes(original)
        subprocess.run(self.command + ["apply", str(self.target)], check=True, capture_output=True)
        self.assertEqual(self.target.read_bytes(), original.replace(b'"old"', b'"new"'))
        status = subprocess.run(self.command + ["status", str(self.target)], check=True, capture_output=True)
        self.assertEqual(status.stdout, b"")

    def test_invalid_toml_is_rejected(self):
        original = b'model = "unterminated\n'
        result = self.render(original, 'model = "new"\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.target.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
