# reviewerguideR 0.1.2

Released: 2026-07-20

## Highlights

- Added optional LangGraph orchestration prototypes for deterministic harness
  runs, QC-aware routing, human approval gates, and metadata-only context
  previews.
- Added CDISC Pilot Project support as an external, opt-in example source while
  keeping package fixtures synthetic or anonymous.
- Added deterministic mock LLM drafting helpers that keep subject-level records
  out of LLM paths and fail closed for unsupported providers.
- Expanded Japanese usage documentation for the harness workflow, including the
  LLM-related pieces.

## Quality

- Kept the LangGraph prototype outside the R source package build.
- Confirmed GitHub Actions R CMD check on Ubuntu and Windows for the LangGraph
  integration PR.
- Added tests for external fixture planning, mock LLM drafting, manifest
  handling, and LangGraph routing behavior.

# reviewerguideR 0.1.1

Released: 2026-06-19

## Highlights

- Switched DOCX rendering to an R Markdown + officedown workflow.
- Added `templates/reviewers-guide.Rmd` as the editable document source for
  harness projects.
- Added `templates/word/base.docx` as the single Word style base for generated
  reviewer guide drafts.
- Kept the officer/flextable direct renderer as an explicit fallback with
  `rg_render_docx(..., engine = "officer")`.
- Added validation coverage proving that custom Rmd sources are reflected in
  generated DOCX output.

## Quality

- Confirmed GitHub Actions R CMD check on Ubuntu and Windows.
- Confirmed local anonymous ADRG/cSDRG demo generation with QC pass.
- Tightened `.Rbuildignore` so local check/build artifacts and macOS metadata do
  not enter source package builds.

# reviewerguideR 0.1.0

Initial public MVP release.

- Generated ADRG and cSDRG draft DOCX files from define.xml and validation
  finding CSV/XLSX metadata.
- Added evidence tables, source manifests, QC reports, and QC summaries.
- Added deterministic dry-run drafting and guarded stubs for future LLM, RAG,
  GraphRAG, and integrated guide workflows.
