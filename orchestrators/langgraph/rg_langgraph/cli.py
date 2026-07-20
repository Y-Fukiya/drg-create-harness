"""Command-line entrypoint for the optional LangGraph harness prototype."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .graph import build_graph, run_linear_workflow


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Optional LangGraph wrapper for reviewerguideR.")
    parser.add_argument("--repo-root", default=Path.cwd(), help="Repository root. Default: current directory.")
    parser.add_argument("--project", required=True, help="Harness project under .harness/ or studies/.")
    parser.add_argument("--guide", default="both", choices=["both", "adrg", "csdrg"])
    parser.add_argument("--llm-mode", default="mock", choices=["dry_run", "mock", "ellmer"])
    parser.add_argument("--copy-example", default="none", choices=["none", "synthetic", "anonymous"])
    parser.add_argument("--external-example", default="none", choices=["none", "cdisc-pilot"])
    parser.add_argument("--external-source", default=None)
    parser.add_argument("--fail-on-qc", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Actually run scripts/run_harness.R.")
    parser.add_argument("--require-approval", action="store_true", help="Stop before execution unless --approved is also set.")
    parser.add_argument("--approved", action="store_true", help="Mark the planned run as human-approved.")
    parser.add_argument("--use-langgraph", action="store_true", help="Require and run through LangGraph.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.llm_mode == "ellmer":
        raise SystemExit("ellmer mode is reserved for future real-provider integration.")

    state = {
        "repo_root": str(Path(args.repo_root).expanduser().resolve()),
        "project": str(Path(args.project).expanduser().resolve()),
        "guide": args.guide,
        "llm_mode": args.llm_mode,
        "copy_example": args.copy_example,
        "external_example": args.external_example,
        "external_source": args.external_source,
        "fail_on_qc": args.fail_on_qc,
        "execute": args.execute,
        "require_approval": args.require_approval,
        "approved": args.approved,
    }

    if args.use_langgraph:
        result = build_graph().invoke(state)
    else:
        result = run_linear_workflow(state)

    print(json.dumps(result, indent=2, ensure_ascii=False))
    command_result = result.get("command_result", {})
    return int(command_result.get("returncode", 0) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
