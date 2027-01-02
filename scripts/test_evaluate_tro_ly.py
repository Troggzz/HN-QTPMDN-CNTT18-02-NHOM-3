"""Safety checks for the real-model evaluation CLI; no Odoo or network needed."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest


class TestEvaluationGuards(unittest.TestCase):
    def invoke(self, db="test_dt17_assistant_cli", port="8086", extra=()):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "result.json"
            command = [sys.executable, str(Path(__file__).with_name("evaluate_tro_ly.py")),
                       "--db", db, "--port", port, "--split", "development",
                       "--password-file", str(Path(folder) / "missing-password"),
                       "--output", str(output), *extra]
            result = subprocess.run(command, capture_output=True, encoding="utf-8",
                                    env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())
            # Guard must reject BEFORE trying to read credentials or call Odoo.
            self.assertNotIn("FileNotFoundError", result.stderr)
            return result.stderr

    def test_rejects_non_test_database(self):
        self.assertIn("test_dt17_assistant_*", self.invoke(db="production"))

    def test_rejects_main_odoo_port(self):
        self.assertIn("invalid choice", self.invoke(port="8069"))

    def test_rejects_old_demo_port(self):
        self.assertIn("invalid choice", self.invoke(port="8085"))

    def test_mismatched_runtime_cannot_be_reported_as_matching_source(self):
        with tempfile.TemporaryDirectory() as folder:
            runtime = Path(folder) / "tro_ly.py"
            runtime.write_text("# old runtime\n", encoding="utf-8")
            self.assertIn("runtime khác", self.invoke(extra=("--runtime-source", str(runtime))))


if __name__ == "__main__":
    unittest.main()
