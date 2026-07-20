"""Small, testable harness tools used by the optional LangGraph prototype."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


class HarnessSafetyError(ValueError):
    """Raised when a requested harness action violates local safety rules."""


def as_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def require_safe_project_path(project: str | Path) -> Path:
    """Allow prototype runs only in ignored local harness project folders."""

    project_path = as_path(project)
    parts = project_path.parts
    if ".harness" in parts or "studies" in parts:
        return project_path
    raise HarnessSafetyError(
        "LangGraph prototype project paths must live under .harness/ or studies/."
    )


def build_run_harness_command(
    *,
    repo_root: str | Path,
    project: str | Path,
    guide: str = "both",
    llm_mode: str = "mock",
    copy_example: str = "none",
    external_example: str = "none",
    external_source: str | Path | None = None,
    fail_on_qc: bool = False,
    execute: bool = False,
) -> list[str]:
    """Build a shell-free Rscript command for scripts/run_harness.R."""

    repo = as_path(repo_root)
    project_path = require_safe_project_path(project)
    if llm_mode == "ellmer":
        raise HarnessSafetyError("ellmer mode is not enabled in the LangGraph prototype.")

    command = [
        "Rscript",
        str(repo / "scripts" / "run_harness.R"),
        "--project",
        str(project_path),
        "--guide",
        guide,
        "--llm-mode",
        llm_mode,
    ]
    if copy_example and copy_example != "none":
        command.extend(["--copy-example", copy_example])
    if external_example and external_example != "none":
        command.extend(["--external-example", external_example])
    if external_source:
        command.extend(["--external-source", str(as_path(external_source))])
    if fail_on_qc:
        command.append("--fail-on-qc")
    return command


def run_command(command: list[str], *, cwd: str | Path) -> dict[str, Any]:
    """Run a command without invoking a shell and return auditable output."""

    result = subprocess.run(
        command,
        cwd=str(as_path(cwd)),
        text=True,
        capture_output=True,
        check=False,
    )
    return {
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def write_context_preview(
    *,
    project: str | Path,
    llm_mode: str,
    command: list[str],
    summary: dict[str, Any] | None = None,
) -> Path:
    """Write an auditable metadata-only context preview for the graph state."""

    project_path = require_safe_project_path(project)
    preview_path = project_path / "work" / "langgraph" / "context_preview.json"
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    summary = summary or {}
    preview = {
        "llm_mode": llm_mode,
        "metadata_only": True,
        "dataset_records_allowed": False,
        "external_provider_allowed": False,
        "command": command,
        "manifest_path": str(project_path / "work" / "manifest.json"),
        "summary_path": str(project_path / "output" / "harness_summary.json"),
        "draft_paths": {
            "adrg": str(project_path / "work" / "drafts" / "adrg_draft.json"),
            "csdrg": str(project_path / "work" / "drafts" / "csdrg_draft.json"),
        },
        "guide_status": summary.get("guide_status", {}),
        "human_review_required": bool(summary.get("human_review_required", True)),
        "blocked_inputs": [
            "subject-level records",
            "XPT/SAS7BDAT/Parquet/RDS dataset files",
            "ADaM/SDTM-like CSV/XLSX dataset files",
            "sponsor documents and credentials",
        ],
    }
    preview_path.write_text(json.dumps(preview, indent=2, ensure_ascii=False), encoding="utf-8")
    return preview_path


def load_harness_summary(summary_path: str | Path) -> dict[str, Any]:
    """Load output/harness_summary.json and add compact review state fields."""

    path = as_path(summary_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    guides = data.get("guides") or data.get("outputs") or {}
    guide_status = {
        name: (guide.get("qc", {}) or {}).get("summary_status", guide.get("qc_status", "unknown"))
        for name, guide in guides.items()
        if isinstance(guide, dict)
    }
    fail_rows = {
        name: int((guide.get("qc", {}) or {}).get("fail_rows", guide.get("fail_rows", 0)) or 0)
        for name, guide in guides.items()
        if isinstance(guide, dict)
    }
    data["guide_status"] = guide_status
    total_fail_rows = int(data.get("total_qc_fail_rows", 0) or 0)
    data["human_review_required"] = any(
        status != "pass" for status in guide_status.values()
    ) or any(count > 0 for count in fail_rows.values()) or total_fail_rows > 0
    return data
