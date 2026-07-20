import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rg_langgraph.graph import run_linear_workflow  # noqa: E402


class GraphWorkflowTests(unittest.TestCase):
    def test_stops_before_execution_when_human_approval_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            result = run_linear_workflow(
                {
                    "repo_root": str(repo),
                    "project": str(repo / ".harness" / "approval-demo"),
                    "llm_mode": "mock",
                    "execute": True,
                    "require_approval": True,
                    "approved": False,
                }
            )

        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(result["next_action"], "human_approval")
        self.assertNotIn("command_result", result)

    def test_qc_review_result_routes_to_human_review_and_writes_context_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            project = repo / ".harness" / "review-demo"
            (project / "output").mkdir(parents=True)
            (project / "work" / "drafts").mkdir(parents=True)
            (project / "output" / "harness_summary.json").write_text(
                json.dumps(
                    {
                        "outputs": {
                            "adrg": {"qc": {"summary_status": "review", "fail_rows": 1}},
                            "csdrg": {"qc": {"summary_status": "pass", "fail_rows": 0}},
                        },
                        "total_qc_fail_rows": 1,
                    }
                ),
                encoding="utf-8",
            )

            result = run_linear_workflow(
                {
                    "repo_root": str(repo),
                    "project": str(project),
                    "llm_mode": "mock",
                    "execute": False,
                    "approved": True,
                }
            )

            preview_path = Path(result["context_preview_path"])
            preview = json.loads(preview_path.read_text(encoding="utf-8"))

        self.assertEqual(result["next_action"], "human_review")
        self.assertTrue(result["human_review_required"])
        self.assertTrue(preview["metadata_only"])
        self.assertFalse(preview["dataset_records_allowed"])
        self.assertEqual(preview["guide_status"]["adrg"], "review")

    def test_pass_qc_routes_to_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            project = repo / ".harness" / "pass-demo"
            (project / "output").mkdir(parents=True)
            (project / "output" / "harness_summary.json").write_text(
                json.dumps(
                    {
                        "outputs": {
                            "adrg": {"qc": {"summary_status": "pass", "fail_rows": 0}},
                            "csdrg": {"qc": {"summary_status": "pass", "fail_rows": 0}},
                        },
                        "total_qc_fail_rows": 0,
                    }
                ),
                encoding="utf-8",
            )

            result = run_linear_workflow(
                {
                    "repo_root": str(repo),
                    "project": str(project),
                    "llm_mode": "mock",
                    "execute": False,
                    "approved": True,
                }
            )

        self.assertEqual(result["next_action"], "complete")
        self.assertFalse(result["human_review_required"])

    def test_plan_without_execution_routes_to_execute_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            result = run_linear_workflow(
                {
                    "repo_root": str(repo),
                    "project": str(repo / ".harness" / "plan-demo"),
                    "llm_mode": "mock",
                    "execute": False,
                }
            )

        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["next_action"], "execute_harness")


if __name__ == "__main__":
    unittest.main()
