# Reviewer Guide Draft Harness の使い方

この文書は、大学生でも流れを追えるくらいの粒度で、この harness の
使い方を説明します。専門用語はできるだけ短く説明します。

## これは何をする道具か

この harness は、ADRG と cSDRG という reviewer guide の下書きを作る
ためのローカル実行ツールです。

ざっくり言うと、次の流れです。

1. `define.xml` と validation finding CSV/XLSX を用意する。
2. harness がそれらを読み、データセット名、変数名、validation finding、
   evidence ID などを取り出す。
3. Word の下書き DOCX を作る。
4. QC ファイルを作り、どこを人間が確認すべきかを示す。

生成される DOCX は最終版ではありません。必ず人間が確認します。

## 最初に覚える言葉

- `define.xml`: データセットや変数の説明書。
- validation finding: Pinnacle 21 などのチェック結果。
- ADRG: ADaM 用の reviewer guide。
- cSDRG: SDTM 用の reviewer guide。
- evidence ID: 文章の根拠になった metadata 行を追跡するための ID。
- LLM: ChatGPT のような大規模言語モデル。
- mock LLM: 本物の外部AIには送らず、LLM風の出力形式だけをローカルで再現するモード。

## まずサンプルを動かす

macOS または Linux:

```bash
git clone https://github.com/Y-Fukiya/drg-create-harness.git
cd drg-create-harness
make run-example PROJECT=.harness/rg-demo EXAMPLE=anonymous
```

Windows PowerShell:

```powershell
git clone https://github.com/Y-Fukiya/drg-create-harness.git
cd drg-create-harness
.\scripts\run_harness.ps1 -Project .\.harness\rg-demo -CopyExample anonymous
```

成功すると、主に次のファイルができます。

```text
.harness/rg-demo/
  output/
    adrg_draft.docx
    csdrg_draft.docx
    harness_summary.json
  work/
    manifest.json
    extracted/
    evidence/
    qc/
```

まず見るべきものは `output/adrg_draft.docx` と
`output/csdrg_draft.docx` です。

## 自分のデータで動かす

プロジェクトを作ります。

macOS または Linux:

```bash
make init PROJECT=studies/ABC-001 STUDY_ID=ABC-001
```

Windows PowerShell:

```powershell
.\scripts\run_harness.ps1 -Project .\studies\ABC-001 -StudyId ABC-001 -Init -NoRun
```

次のようにファイルを置きます。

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

実行します。

macOS または Linux:

```bash
make run PROJECT=studies/ABC-001 GUIDE=both
```

Windows PowerShell:

```powershell
.\scripts\run_harness.ps1 -Project .\studies\ABC-001 -Guide both
```

## LLM なしの通常モード

何も指定しない場合は、基本的に `dry_run` です。

```bash
Rscript scripts/run_harness.R --project studies/ABC-001 --guide both
```

これは外部AIを使いません。抽出済みmetadataをもとに、決まったルールで
下書きを作ります。新しい study project を最初に確認するときは、この
モードから始めるのが安全です。

## LLM mock モード

LLM mock モードは、本物のLLMを呼ばずに、LLMを使う予定の処理の形だけを
再現するモードです。

macOS または Linux:

```bash
Rscript scripts/run_harness.R --project .harness/rg-demo --copy-example anonymous --llm-mode mock
```

Windows PowerShell:

```powershell
.\scripts\run_harness.ps1 -Project .\.harness\rg-demo -CopyExample anonymous -LlmMode mock
```

このモードでは、各セクションに次のような情報が付きます。

- draft text
- evidence IDs
- context IDs
- warnings
- confidence
- human review flag

つまり、「もし将来LLMを使うなら、どのmetadataを根拠に、どんな形の出力を
受け取るか」を安全に確認できます。

## LLM モードの違い

`--llm-mode` には主に3つあります。

```text
dry_run  = 普通のローカル下書き。外部AIなし。
mock     = LLM風の構造化出力をローカルで再現。外部AIなし。
ellmer   = 将来の本物LLM接続用。MVPではfail-closed。
```

`fail-closed` とは、危ない可能性があるときに勝手に進まず、止まる設計の
ことです。つまり、意図しない外部送信を避けます。

## LLM に入るもの、入らないもの

mock LLM context に入るもの:

- `define.xml` から抽出したデータセットmetadata
- `define.xml` から抽出した変数metadata
- validation finding CSV/XLSX の行
- evidence ID
- context ID

LLM/RAG 経路に入れないもの:

- XPT ファイル
- SAS7BDAT、Parquet、RDS などのデータセットファイル
- analysis/tabulation 配下の ADaM/SDTM らしい CSV/XLSX データセット
- subject-level records
- sponsor document
- protocol、SAP、CSR、aCRF
- API key や credential

重要なのは、LLM経路は metadata-only という点です。被験者レベルの実データを
LLMに渡す設計ではありません。

## mock LLM の結果を見る場所

mock mode の後は、次を見ます。

```text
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

読み物として見るのは DOCX です。

どの根拠から文章が作られたかを見るなら、`work/drafts/*.json`、
`work/evidence/`、`work/qc/` を確認します。

## CDISC Pilot Project を使う場合

CDISC Pilot Project は公開されている現実に近いサンプルです。ただし、この
repository には同梱しません。使う人がローカルに取得して、外部fixtureとして
使います。

macOS または Linux:

```bash
git clone https://github.com/cdisc-org/sdtm-adam-pilot-project .harness/external/cdisc-pilot
Rscript scripts/run_harness.R --project .harness/rg-cdisc-pilot --external-example cdisc-pilot --llm-mode mock
```

Windows PowerShell:

```powershell
git clone https://github.com/cdisc-org/sdtm-adam-pilot-project .\.harness\external\cdisc-pilot
.\scripts\run_harness.ps1 -Project .\.harness\rg-cdisc-pilot -ExternalExample cdisc-pilot -LlmMode mock
```

harness project にコピーされるのは `define.xml` metadata だけです。XPT や PDF
は外部ディレクトリに残し、repository には入れません。

## よくある確認ポイント

- DOCX が生成されているか。
- `harness_summary.json` の QC status がどうなっているか。
- `work/qc/qc_report.csv` に fail や review required があるか。
- draft text の根拠になる evidence ID が付いているか。
- mock LLM mode で subject-level data が context に入っていないか。

## 最後に

この harness は「提出物を自動で完成させる道具」ではありません。

目的は、metadata から一貫した下書きを作り、根拠とQCを残し、人間のレビューを
楽にすることです。LLM mock mode も同じで、AIに丸投げするためではなく、
安全なLLM連携の形を確認するためのものです。
