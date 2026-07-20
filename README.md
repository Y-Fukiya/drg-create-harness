# Reviewer Guide Draft Harness

This repository is a local harness for creating draft ADRG and cSDRG reviewer
guides from structured metadata, especially `define.xml` and validation finding
CSV/XLSX files.

The R package code is the engine. Most users should use the harness commands:
put study inputs under a project `source/` directory, run one command, and
review the generated DOCX drafts and QC artifacts.

Generated documents are evidence-bound drafts. They are not submission-ready
reviewer guides without human review.

## Plain-English Overview

Think of the harness as a report-writing helper for reviewer guides.

1. You put source files into a study project.
   The most important inputs are `define.xml` files and validation finding
   CSV/XLSX files.
2. The harness reads those files and turns them into structured metadata.
   For example, it extracts dataset names, variable names, validation findings,
   evidence IDs, and QC rows.
3. The harness drafts ADRG and cSDRG Word files from that metadata.
   The Word files are useful first drafts, not final regulatory documents.
4. If you enable the LLM-shaped mock mode, the draft text is built through the
   same structured-output path that a real LLM integration will use later.
   In the current MVP, this is deterministic and does not call an external AI
   service.

The important safety idea is simple: the LLM path is metadata-only. Subject
records and dataset files are not sent into the LLM or RAG path.

For a beginner-friendly Japanese walkthrough, including the LLM mock workflow,
see [docs/usage-ja.md](docs/usage-ja.md).

An optional LangGraph orchestration prototype lives under
[orchestrators/langgraph](orchestrators/langgraph). It wraps the existing R
harness CLI, defaults to local `mock` LLM mode, and is excluded from the R
package build.

## What It Produces

A harness run creates:

- `output/adrg_draft.docx`
- `output/csdrg_draft.docx`
- `output/harness_summary.json`
- `work/manifest.json`
- extracted metadata CSV files under `work/extracted/`
- evidence rows under `work/evidence/`
- QC rows and summaries under `work/qc/`

## Safety First

This repository contains only synthetic and anonymous fixtures under
`inst/extdata/`. Do not commit real study data, subject-level datasets, sponsor
documents, protocol PDFs, SAPs, CSRs, aCRFs, API keys, or generated study
projects. Local `studies/` and `.harness/` directories are ignored by git and by
R package builds for that reason.

## Prerequisites

- R 4.1 or later
- Pandoc, for rendering the R Markdown/officedown DOCX template
- Git, if you want to clone the repository
- Optional: GNU Make on macOS/Linux for the `make ...` shortcuts
- Optional: `readxl` for richer XLSX validation finding imports

Install required R packages from the repository root:

```r
install.packages(c(
  "cli", "digest", "dplyr", "flextable", "fs", "glue", "jsonlite",
  "officedown", "officer", "purrr", "rmarkdown", "stringr",
  "tibble", "xml2", "yaml"
))
```

## Quick Start: macOS

Clone and enter the repository:

```bash
git clone https://github.com/Y-Fukiya/drg-create-harness.git
cd drg-create-harness
```

Run the bundled anonymous example:

```bash
make run-example PROJECT=.harness/rg-demo EXAMPLE=anonymous
```

Create your own study project:

```bash
make init PROJECT=studies/ABC-001 STUDY_ID=ABC-001
```

Copy your `define.xml` and validation CSV/XLSX files into
`studies/ABC-001/source/`, then run:

```bash
make run PROJECT=studies/ABC-001 GUIDE=both
```

If `make` is not available, use R directly:

```bash
Rscript scripts/run_harness.R --project studies/ABC-001 --study-id ABC-001 --guide both
```

For a guided prompt flow:

```bash
Rscript scripts/run_harness.R --interactive --project studies/ABC-001
```

Run the same example with LLM-shaped mock drafting:

```bash
Rscript scripts/run_harness.R --project .harness/rg-demo --copy-example anonymous --llm-mode mock
```

## Quick Start: Windows PowerShell

Clone and enter the repository:

```powershell
git clone https://github.com/Y-Fukiya/drg-create-harness.git
cd drg-create-harness
```

Run the bundled anonymous example:

```powershell
.\scripts\run_harness.ps1 -Project .\.harness\rg-demo -CopyExample anonymous
```

Create your own study project:

```powershell
.\scripts\run_harness.ps1 -Project .\studies\ABC-001 -StudyId ABC-001 -Init -NoRun
```

Copy your `define.xml` and validation CSV/XLSX files into
`.\studies\ABC-001\source\`, then run:

```powershell
.\scripts\run_harness.ps1 -Project .\studies\ABC-001 -Guide both
```

For the same guided prompt flow on Windows:

```powershell
.\scripts\run_harness.ps1 -Project .\studies\ABC-001 -Interactive
```

Run the same example with LLM-shaped mock drafting:

```powershell
.\scripts\run_harness.ps1 -Project .\.harness\rg-demo -CopyExample anonymous -LlmMode mock
```

## Quick Start: Windows Command Prompt

```bat
git clone https://github.com/Y-Fukiya/drg-create-harness.git
cd drg-create-harness
scripts\run_harness.cmd --project .harness\rg-demo --copy-example anonymous
scripts\run_harness.cmd --project studies\ABC-001 --study-id ABC-001 --guide both --init --no-run
```

Copy your `define.xml` and validation CSV/XLSX files into
`studies\ABC-001\source\`, then run:

```bat
scripts\run_harness.cmd --project studies\ABC-001 --guide both
```

## Mock LLM Drafting

Use deterministic mock drafting when you want LLM-shaped guide sections without
API keys or provider calls:

```bash
Rscript scripts/run_harness.R --project .harness/rg-demo --copy-example anonymous --llm-mode mock
```

Mock drafting uses metadata-only context from `define.xml` extraction and
validation findings. XPT contents and ADaM/SDTM-like dataset files, including
CSV/XLSX files under analysis or tabulation data paths, are excluded from LLM
context. The generated DOCX files remain drafts and require human review before
any submission use.

At the R engine level, the same mode is available with
`rg_draft_guide(mode = "mock")`.

### What The LLM Modes Mean

The `--llm-mode` option controls how guide text is drafted:

- `dry_run`: default mode. It creates rule-based draft text from extracted
  metadata. Use this first when checking a new project.
- `mock`: deterministic LLM-shaped mode. It creates structured draft sections
  with evidence IDs and context IDs, but it does not call OpenAI, Anthropic, or
  any other external provider. This is the best mode for testing the LLM
  workflow safely.
- `ellmer`: reserved for future real-provider integration. In the MVP it is
  fail-closed, so it stops instead of silently sending data somewhere.

Use `mock` when you want to test how an LLM-backed workflow will behave, but
you still want the run to be reproducible and local.

### What Goes Into The Mock LLM Context

The mock LLM context is built from extracted metadata:

- dataset and variable metadata from `define.xml`
- validation finding rows from CSV/XLSX files
- evidence IDs that point back to the extracted source metadata
- context IDs that show which metadata rows were used for each drafted section

The mock LLM context does not include:

- XPT files
- SAS7BDAT, Parquet, or RDS dataset files
- ADaM/SDTM-like CSV/XLSX dataset files under analysis or tabulation paths
- subject-level records
- PDFs, protocols, SAPs, CSRs, aCRFs, or sponsor documents

That means a mock run is safe for checking the workflow shape, but the resulting
guide is still a draft and must be reviewed by a person.

### How To Read A Mock LLM Run

After running `--llm-mode mock`, look at these files:

```text
.harness/rg-demo/
  output/
    adrg_draft.docx
    csdrg_draft.docx
    harness_summary.json
  work/
    drafts/
      adrg_draft.json
      csdrg_draft.json
    manifest.json
    qc/
      qc_summary.csv
      qc_report.csv
```

Use the DOCX files for human reading. Use the JSON files when you want to check
which sections were generated, which evidence IDs were used, and whether the
mock output stayed deterministic.

## CDISC Pilot External Fixture

CDISC Pilot content is optional and external; it is not bundled in
`inst/extdata/`. To use it locally, clone the upstream project under the default
external fixture path:

```bash
git clone https://github.com/cdisc-org/sdtm-adam-pilot-project .harness/external/cdisc-pilot
Rscript scripts/run_harness.R --project .harness/rg-cdisc-pilot --external-example cdisc-pilot --llm-mode mock
```

The harness records the upstream URL, optional commit SHA when available,
attribution, disclaimer source, and local file hashes in the project work area.
If the source lives somewhere else, pass `--external-source PATH`.
Only `define.xml` metadata files are copied into the harness project. CDISC
Pilot datasets and PDFs remain external and should not be committed.

## Expected Input Layout

For both macOS and Windows, a study project should look like this:

```text
studies/ABC-001/
  source/
    analysis/
      define.xml
      validation/
        adam_validation.csv
    tabulation/
      define.xml
      validation/
        sdtm_validation.csv
```

CSV is the safest validation finding format for the MVP. XLSX is supported with
`readxl` when installed; otherwise the built-in fallback handles only simple
single-sheet workbooks.

## Validation Column Mapping

Validation finding exports often use company-specific or tool-specific column
names. Edit `config.yml` when the built-in defaults do not pick up the right
columns:

```yaml
validation:
  column_mapping:
    rule_id: ["Finding Identifier", "Rule Reference"]
    severity: ["Impact Classification", "Finding Grade"]
    dataset_name: ["Dataset Code", "Data Set"]
    variable_name: ["Variable Code", "Variable Column"]
    message: ["Finding Narrative", "Finding Text"]
    count: ["Records Impacted", "Rows Impacted"]
    sponsor_explanation: ["Response Text"]
    status: ["Review Disposition"]
```

Mapped names are tried before the default names, so you can add only the fields
that differ from your validation export.

## Expected Output Layout

```text
studies/ABC-001/
  templates/
    reviewers-guide.Rmd
    word/
      base.docx
  output/
    adrg_draft.docx
    csdrg_draft.docx
    harness_summary.json
  work/
    manifest.json
    extracted/
      define_valuelevel.csv
    evidence/
    qc/
      adrg_qc_report.csv
      csdrg_qc_report.csv
      qc_report.csv
      adrg_qc_summary.csv
      csdrg_qc_summary.csv
      qc_summary.csv
```

See `harness/README.md` for the full directory contract and CLI options.

See `docs/release-checklist.md` for the local release checks and
`docs/post-mvp-roadmap.md` for real ellmer provider, ragnar, iADRG/icSDRG,
GraphRAG, Tauri, and shinylive direction. See `docs/github-publish.md` before
publishing the repository to GitHub.

## Direct R Engine Example

For direct package-level use:

```r
library(reviewerguideR)

proj <- tempfile("study-")
rg_init_project(proj, study_id = "TEST-001")

# User copies define.xml and validation CSV/XLSX into source folders.
rg_scan_sources(proj)
rg_extract_metadata(proj)
rg_draft_guide(proj, guide_type = "adrg", mode = "dry_run")
rg_qc(proj, guide_type = "adrg")
rg_qc_summary(proj, guide_type = "adrg")
rg_render_docx(proj, guide_type = "adrg")
```

## Word Rendering Model

DOCX rendering is centered on R Markdown plus `officedown`.

- `templates/reviewers-guide.Rmd` is the editable document source.
- `templates/word/base.docx` is the single Word style base.
- `config.yml` controls which Rmd, reference DOCX, and output file are used.
- `flextable` is used for generated metadata, validation, value-level, and QC
  tables.
- `officer` remains available as an explicit fallback with
  `rg_render_docx(..., engine = "officer")`.

The `template` argument to `rg_render_docx()` is kept as a backward-compatible
alias for `reference_docx`. Under the officedown path, a DOCX template is used
for styles, not as a body shell whose existing paragraphs are imported.

## Scope

This MVP supports single-study ADRG/cSDRG draft generation, basic `define.xml`
metadata extraction, validation finding CSV/XLSX import, evidence table
generation, QC reporting, and DOCX output through R Markdown, `officedown`,
`officer`, and `flextable`.
For XLSX validation imports, `readxl` is used when installed; otherwise the
package falls back to a minimal built-in reader for simple first-sheet workbooks.
The fallback intentionally does not support multi-sheet workbooks, merged cells,
formula cells, or complex type inference. Install `readxl` or export validation
findings as flat CSV when those features are needed.
Sheet selection is intentionally not exposed in the MVP; XLSX imports read the
first sheet only.

The `define.xml` parser extracts datasets, variables, codelists, external
codelist dictionary/version attributes, methods, origin attributes and details,
leaf locations, and a limited ValueListDef/WhereClauseDef view into
`work/extracted/define_valuelevel.csv`. This value-level support is intentionally
limited to ItemRef and RangeCheck metadata that can be represented as a flat
table. More complex define.xml relationships are flagged as human-review items
instead of being silently treated as fully supported.

QC output includes both row-oriented reports and one-row summaries. The
guide-specific reports are written as `work/qc/adrg_qc_report.csv` and
`work/qc/csdrg_qc_report.csv`; the compatibility `work/qc/qc_report.csv`
contains the latest guide run. Summary CSV files include `summary_status`,
warning/error fail counts, review-required rows, manifest drift, and missing
evidence counts. The `needs_human_review` signal is based on structural
conditions such as TBD text, missing evidence, or unsupported metadata, not on
boilerplate prose reminding users to review the draft.

`rg_extract_metadata()` uses the existing `work/manifest.json` when present and
does not automatically rescan source files. If no manifest exists yet, it runs
an initial `rg_scan_sources()` for convenience. This keeps first use simple
while making later extraction runs reproducible. Run `rg_scan_sources()` again
when the source file set should intentionally change; stale file hashes are
surfaced by QC warnings.

`rg_draft_guide()` follows the same pattern for extracted metadata. If extracted
CSV files are missing, it runs `rg_extract_metadata()` for first-use convenience.
If extracted CSV files already exist, it drafts from those files and does not
re-extract automatically.

`rg_render_docx()` intentionally continues even when QC rows have
`status = "fail"`. The package prioritizes producing a reviewable draft; QC
issues remain visible in `work/qc/` and in the unresolved items section where
applicable. The primary renderer uses `officedown::rdocx_document()` so Markdown
content, YAML output options, Word styles, and generated `flextable` tables flow
through one DOCX build step. When QC summary artifacts exist, DOCX output
appends a compact QC summary table so reviewers can see the draft status without
opening the CSV first.

Human review is required. The generated documents are drafts and are not
submission-ready reviewer guides.

Subject-level data is not sent to LLM paths. XPT and dataset-like files,
including ADaM/SDTM-like CSV/XLSX files, are excluded from LLM and RAG
eligibility by the source scanner.

GraphRAG, iADRG/icSDRG, Quarto multi-output publishing, Tauri, shinylive
production packaging, and PDF conversion are future work. Stable stubs are
included for those extension points. shinylive is reserved for demos or UI
prototypes rather than production processing. If the workflow becomes an app,
the intended direction is Tauri with a local R sidecar; heavier `officedown`,
`officer`, `flextable`, `ellmer`, and `ragnar` work should stay in that local R
process.

LangGraph is treated as an optional orchestration layer, not as part of the R
package engine. The prototype in `orchestrators/langgraph` can plan or execute
safe local harness runs while preserving the existing metadata-only LLM policy.

## CI

The repository includes a GitHub Actions workflow at
`.github/workflows/R-CMD-check.yaml` that runs R CMD check on pushes and pull
requests to `master` or `main` on Ubuntu and Windows.
