import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]


class PromptHookTests(unittest.TestCase):
    def run_hook(self, vault, wiki):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copyfile(SCRIPTS / "codex-prompt-submit.py", root / "codex-prompt-submit.py")
            (root / "prompt-context.py").write_text(vault, encoding="utf-8")
            (root / "openwiki-context.py").write_text(wiki, encoding="utf-8")
            start = time.monotonic()
            result = subprocess.run([sys.executable, "-X", "utf8", str(root / "codex-prompt-submit.py")], input=b'{"prompt":"test"}', capture_output=True, timeout=7)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            self.assertLess(time.monotonic() - start, 7)
            return json.loads(result.stdout)

    def test_both_backends_and_utf8(self):
        result = self.run_hook("import sys; assert 'test' in sys.stdin.read(); print('vault')", "print('OpenWiki 中文')")
        self.assertEqual(result["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertEqual(result["hookSpecificOutput"]["additionalContext"], "vault\nOpenWiki 中文")

    def test_slow_or_failed_backend_does_not_block_other(self):
        result = self.run_hook("import time; time.sleep(15)", "print('OpenWiki')")
        self.assertEqual(result["hookSpecificOutput"]["additionalContext"], "OpenWiki")
        self.assertEqual(self.run_hook("raise RuntimeError('failure')", "print('')"), {})

    def test_empty_context(self):
        self.assertEqual(self.run_hook("pass", "pass"), {})

    def test_two_slow_backends_return_valid_empty_context(self):
        slow = "import time; time.sleep(15)"
        self.assertEqual(self.run_hook(slow, slow), {})

    def test_migration_is_idempotent_and_keeps_other_hooks(self):
        fn = runpy.run_path(str(SCRIPTS / "configure_codex_hooks.py"))["add_command_hook"]
        item = {"type": "command", "command": "old-wsl", "timeout": 5, "statusMessage": "unchanged"}
        other = {"type": "command", "command": "orca", "timeout": 10}
        settings = {"hooks": {"UserPromptSubmit": [{"hooks": [item]}, {"hooks": [other]}]}}
        args = (settings, "UserPromptSubmit", "native-python", None)
        kwargs = dict(legacy_command="old-linux", alternate_legacy_command="old-wsl", timeout=10, status_message="unused")
        self.assertTrue(fn(*args, **kwargs))
        self.assertFalse(fn(*args, **kwargs))
        self.assertEqual(item, {"type": "command", "command": "native-python", "timeout": 10, "statusMessage": "unchanged"})
        self.assertEqual(settings["hooks"]["UserPromptSubmit"][1]["hooks"], [other])


if __name__ == '__main__':
    unittest.main()
