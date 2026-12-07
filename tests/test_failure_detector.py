import importlib.util
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "detect_failure.py"
SPEC = importlib.util.spec_from_file_location("detect_failure", SCRIPT_PATH)
detect_failure = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(detect_failure)


class FailureDetectorTestCase(unittest.TestCase):
    def test_classifies_recognized_failure(self):
        categories = detect_failure.classify_line(
            "Deployment failed: container could not start"
        )
        self.assertIn("docker error", categories)
        self.assertIn("deployment error", categories)

    def test_normal_build_output_is_not_docker_error(self):
        categories = detect_failure.classify_line("Docker image built successfully")
        self.assertNotIn("docker error", categories)

    def test_report_is_generated_from_logs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            report_dir = root / "reports"
            log_dir.mkdir()
            (log_dir / "deployment.log").write_text(
                "Health check failed with HTTP 500\n",
                encoding="utf-8",
            )

            report_path = detect_failure.generate_report(log_dir, report_dir)
            content = report_path.read_text(encoding="utf-8")

            self.assertIn("health-check error", content)
            self.assertTrue(report_path.exists())


if __name__ == "__main__":
    unittest.main()
