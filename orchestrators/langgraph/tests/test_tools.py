import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rg_langgraph.tools import (  # noqa: E402
    HarnessSafetyError,
    build_run_harness_command,
    load_harness_summary,
    require_safe_project_path,
)


class ToolTests(unittest.TestCase):
    def test_builds_mock_command_without_shell(self):
        repo = Path("/repo")
        command = build_run_harness_command(
            repo_root=repo,
            project=repo / ".harness" / "rg-demo",
            guide="both",
            llm_mode="mock",
            copy_example="anonymous",
            external_example="none",
            execute=False,
        )

        self.assertEqual(command[0], "Rscript")
        self.assertEqual(command[1], str(repo / "scripts" / "run_harness.R"))
        self.assertIn("--llm-mode", command)
        self.assertIn("mock", command)
        self.assertIn("--copy-example", command)
        self.assertIn("anonymous", command)
        self.assertNotIn("--fail-on-qc", command)

    def test_builds_cdisc_pilot_external_fixture_command(self):
        repo = Path("/repo")
        source = repo / ".harness" / "external" / "cdisc-pilot"

        command = build_run_harness_command(
            repo_root=repo,
            project=repo / ".harness" / "rg-cdisc-pilot",
            llm_mode="mock",
            external_example="cdisc-pilot",
            external_source=source,
        )

        self.assertIn("--external-example", command)
        self.assertIn("cdisc-pilot", command)
        self.assertIn("--external-source", command)
        self.assertIn(str(source), command)

    def test_rejects_project_outside_harness_or_studies_by_default(self):
        repo = Path("/repo")

        with self.assertRaises(HarnessSafetyError):
            require_safe_project_path(repo / "Desktop" / "study")

        self.assertEqual(require_safe_project_path(repo / ".harness" / "demo"), repo / ".harness" / "demo")
        self.assertEqual(require_safe_project_path(repo / "studies" / "ABC-001"), repo / "studies" / "ABC-001")

    def test_rejects_real_provider_mode_in_prototype(self):
        repo = Path("/repo")

        with self.assertRaises(HarnessSafetyError):
            build_run_harness_command(
                repo_root=repo,
                project=repo / ".harness" / "rg-demo",
                llm_mode="ellmer",
                execute=True,
            )

    def test_loads_summary_fields_for_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary_path = Path(tmp) / "summary.json"
            summary_path.write_text(
                json.dumps(
                    {
                        "project": "/tmp/project",
                        "manifest_rows": 4,
                        "guides": {
                            "adrg": {"qc_status": "pass", "fail_rows": 0},
                            "csdrg": {"qc_status": "review", "fail_rows": 2},
                        },
                    }
                ),
                encoding="utf-8",
            )

            summary = load_harness_summary(summary_path)

        self.assertEqual(summary["manifest_rows"], 4)
        self.assertTrue(summary["human_review_required"])
        self.assertEqual(summary["guide_status"]["adrg"], "pass")
        self.assertEqual(summary["guide_status"]["csdrg"], "review")

    def test_loads_current_harness_summary_outputs_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary_path = Path(tmp) / "summary.json"
            summary_path.write_text(
                json.dumps(
                    {
                        "outputs": {
                            "adrg": {"qc": {"summary_status": "pass", "fail_rows": 0}},
                            "csdrg": {"qc": {"summary_status": "review", "fail_rows": 1}},
                        },
                        "total_qc_fail_rows": 1,
                    }
                ),
                encoding="utf-8",
            )

            summary = load_harness_summary(summary_path)

        self.assertTrue(summary["human_review_required"])
        self.assertEqual(summary["guide_status"]["adrg"], "pass")
        self.assertEqual(summary["guide_status"]["csdrg"], "review")


if __name__ == "__main__":
    unittest.main()
