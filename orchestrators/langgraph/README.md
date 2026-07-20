# Optional LangGraph Orchestrator Prototype

This directory contains an optional Python prototype that orchestrates existing
reviewerguideR harness runs. It does not replace the R engine and it does not
add Python dependencies to the R package.

The prototype is intentionally conservative:

- It calls `scripts/run_harness.R` as the execution boundary.
- It defaults to `--llm-mode mock`.
- It refuses project paths outside `.harness/` or `studies/`.
- It does not enable real LLM provider calls.
- It can run without LangGraph installed for dry-run planning and local tests.

## Install

From the repository root:

```bash
python -m pip install -e orchestrators/langgraph
```

To compile and run the actual LangGraph graph:

```bash
python -m pip install -e "orchestrators/langgraph[langgraph]"
```

## Plan A Harness Run

By default the CLI only prints the command and expected state. It does not run R.

```bash
python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-demo \
  --copy-example anonymous \
  --llm-mode mock
```

## Execute A Harness Run

Add `--execute` when you want the prototype to call the R harness:

```bash
python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-demo \
  --copy-example anonymous \
  --llm-mode mock \
  --execute
```

## Require Human Approval Before Execution

Use `--require-approval` to stop the graph before it calls R. This is the
pattern to use before any future real provider or retrieval step.

```bash
python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-demo \
  --copy-example anonymous \
  --llm-mode mock \
  --execute \
  --require-approval
```

The result will include:

```json
{
  "status": "approval_required",
  "next_action": "human_approval"
}
```

After a person has reviewed the plan/context, run with `--approved`:

```bash
python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-demo \
  --copy-example anonymous \
  --llm-mode mock \
  --execute \
  --require-approval \
  --approved
```

## Context Preview

Each run writes a small metadata-only context preview:

```text
.harness/rg-demo/work/langgraph/context_preview.json
```

The preview records the planned command, metadata-only policy, blocked input
classes, expected manifest/summary paths, draft JSON paths, guide QC status,
and whether human review is required. It does not copy dataset records.

## QC Routing

After loading `output/harness_summary.json`, the prototype sets `next_action`:

- `complete`: all guide QC summaries pass.
- `human_review`: QC status or fail rows indicate review is needed.
- `human_approval`: execution was blocked by `--require-approval`.
- `fix_failure`: the R harness command returned a non-zero exit code.

## CDISC Pilot External Fixture

The prototype can also pass the optional CDISC Pilot external fixture flags to
the R harness:

```bash
git clone https://github.com/cdisc-org/sdtm-adam-pilot-project .harness/external/cdisc-pilot

python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-cdisc-pilot \
  --external-example cdisc-pilot \
  --external-source .harness/external/cdisc-pilot \
  --llm-mode mock \
  --execute
```

The R harness still copies only `define.xml` metadata into the project. CDISC
Pilot datasets and PDFs remain outside the project.

## Use LangGraph Explicitly

After installing the optional `langgraph` extra, add `--use-langgraph`:

```bash
python -m rg_langgraph.cli \
  --repo-root . \
  --project .harness/rg-demo \
  --copy-example anonymous \
  --llm-mode mock \
  --use-langgraph
```

## Current Graph Shape

```text
prepare_command
  -> approval gate
  -> execute_harness
  -> load_summary
  -> write_context_preview
  -> route_after_qc
```

This is deliberately small. A later real-provider workflow can expand the
middle of the graph:

```text
prepare_command
  -> collect_metadata_only_context
  -> human_approval
  -> draft_or_retrieve
  -> qc
  -> render_docx
```

The R package should continue to own metadata extraction, QC, and DOCX
rendering. LangGraph should remain the optional workflow controller.
