import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from envguard.cli import main


class CliTests(unittest.TestCase):
    def test_check_json_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            example = tmp_path / ".env.example"
            env = tmp_path / ".env"
            example.write_text("# @type:int\nPORT=8000\n", encoding="utf-8")
            env.write_text("PORT=3000\n", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["check", "--env", str(env), "--example", str(example), "--format", "json"])
            self.assertEqual(code, 0)
            payload = json.loads(buf.getvalue())
            self.assertTrue(payload["ok"])

            env.write_text("PORT=invalid\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["check", "--env", str(env), "--example", str(example), "--format", "json"])
            self.assertEqual(code, 1)
            payload = json.loads(buf.getvalue())
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["error_count"], 1)

    def test_sync_redacts_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env = tmp_path / ".env"
            out = tmp_path / ".env.example"
            env.write_text("# DB\nDB_PASSWORD=supersecret\nPORT=5432\n", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["sync", "--env", str(env), "--example", str(out), "--write"])
            self.assertEqual(code, 0)
            content = out.read_text(encoding="utf-8")
            self.assertIn("DB_PASSWORD=your-secret-here", content)
            self.assertIn("PORT=your-port", content)
            self.assertNotIn("supersecret", content)


if __name__ == "__main__":
    unittest.main()
