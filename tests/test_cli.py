import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from trading_bot.cli import main


class CLITests(unittest.TestCase):
    def test_dry_run_prints_summary_and_writes_log(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log_file = Path(directory) / "test.log"
            output = StringIO()

            with redirect_stdout(output):
                exit_code = main(
                    [
                        "--symbol",
                        "BTCUSDT",
                        "--side",
                        "BUY",
                        "--type",
                        "MARKET",
                        "--quantity",
                        "0.001",
                        "--dry-run",
                        "--log-file",
                        str(log_file),
                    ]
                )

            self.assertEqual(exit_code, 0)
            self.assertIn("Order request summary:", output.getvalue())
            self.assertIn("SUCCESS:", output.getvalue())
            self.assertIn("Dry-run order request", log_file.read_text(encoding="utf-8"))

    def test_invalid_input_returns_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            error_output = StringIO()
            with redirect_stderr(error_output):
                exit_code = main(
                    [
                        "--symbol",
                        "BTCUSDT",
                        "--side",
                        "HOLD",
                        "--type",
                        "MARKET",
                        "--quantity",
                        "0.001",
                        "--log-file",
                        str(Path(directory) / "test.log"),
                    ]
                )

            self.assertEqual(exit_code, 1)
            self.assertIn("FAILURE:", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()
