# REPRODUCE — P2 (GenoAgent)

Reproduce the n=1,047 evaluation and the headline result. Requires the **P1 shared
foundation** (Qdrant index + n=1,047 cohort) — see P1's `REPRODUCE.md` / DOI first.

> Authoritative methodology + exact flags:
> [`reports/methodology.md`](../../reports/methodology.md) and
> [`reports/agent_architecture.md`](../../reports/agent_architecture.md).

## Verifying without re-running anything

Most readers want to check the reported numbers, not regenerate them. That path is
minutes, not a day, and needs no GPU, no vLLM server and no API key: every value in
the paper is re-derived from the saved per-case artefacts by a script under
`scripts/eval/revision/`, deterministic at seed 42.

```bash
python scripts/eval/revision/metric_audit.py        # re-derives every printed Table 1 / Table S13 claim and diffs them
python scripts/eval/revision/cluster_inference.py   # publication-clustered intervals and paired tests
python scripts/eval/revision/interaction_test.py    # system x overlap interaction: primary clustered logistic GEE + sensitivities
python scripts/eval/revision/design_weighted.py     # Horvitz-Thompson population estimates (neurological weight 3144/250)
python scripts/eval/revision/verify_perfect_cells.py  # the three 1.000 cells, without the shared helper
python scripts/eval/revision/distractor_audit.py    # distractor exclusion rule per candidate-list variant
python scripts/eval/revision/tie_diagnostics.py     # rank-1 tie burden behind the Cell D resolution claims
```

`metric_audit.py` prints `N claims checked: N exact` and writes
`reports/p2_revision/wp7_metric_audit.{csv,json}`; any disagreement between a
printed value and its recomputation appears there by name. The full script-by-script
map is the **Verifying the reported numbers** section of `README.md`.

Sections 1-3 below regenerate the results from scratch, which requires the model
weights, the retrieval index and roughly a day of GPU time.

## 0. Preconditions

- P1 foundation present: Qdrant collection `geno_agent_pmc_oa_v1` (52,777,395 pts,
  verified against `data/MANIFEST.tsv`) and `data/test_cases_1050/test_cases.jsonl`.
- Study env `~/pytorch-env` (Python 3.12.3, `torch==2.12.0.dev20260407+cu128`);
  `pyproject.toml` is the authoritative pin set. `.env` configured.
- Local LLM: Qwen3-8B via vLLM 0.20.1. Baselines: Exomiser 14.0.2, LIRICAL 2.4.0.

## 1. Run the cells (D → L → S, plus baselines K/M)

```bash
source ~/pytorch-env/bin/activate
docker compose up -d              # Qdrant
bash scripts/eval/start_vllm.sh   # Qwen3-8B server

bash scripts/eval/run_paper_extension.sh   # D (multi+hybrid) -> L (+CE rerank) -> S (+LEA)
python scripts/eval/run_cell_k.py          # Exomiser HPO-only  (curated baseline)
python scripts/eval/run_cell_m.py          # LIRICAL  HPO-only  (curated baseline)
python scripts/eval/aggregate_metrics.py   # top-1/5/10, MRR, NDCG@10 + bootstrap 95% CIs
```

## 2. Annotation-overlap stratification & robustness

```bash
python scripts/eval/compute_annotation_overlap.py   # per-case annotation-overlap flag
python scripts/eval/run_lopo.py                     # leave-one-paper-out retrieval
python scripts/eval/aggregate_lopo.py
python scripts/eval/multiplicity_correction.py      # Holm / Benjamini-Hochberg
python scripts/eval/weighted_overall.py             # stratum-weighted sensitivity
```

## 3. Optional RAG-quality judges (measurement only — external endpoint)

```bash
# These call an external OpenAI-compatible endpoint (GPT-4o in the paper) to MEASURE
# rationale quality. They never touch gene prioritisation. Set the key in .env:
#   OPENAI_API_KEY=...      (run_ragas.py / run_deepeval.py)
python scripts/eval/run_ragas.py
python scripts/eval/run_deepeval.py
```

## Headline result to reproduce

> Overlap-absent subset (n=282, from 93 publications): geno_agent **Cell S** has the
> highest top-1, **0.858**, against Exomiser HPO-only 0.780 and LIRICAL HPO-only
> 0.777. Both margins (+0.078, +0.082) clear Holm correction at case level and
> **not** under publication-clustered inference (p=0.45 and 0.41), so the system
> **matches** rather than exceeds the curated baselines at rank 1 on the standard
> candidate lists. What survives clustering: the retrieval-and-workflow contribution
> over the identical backbone (+0.191, p<0.001), the post-2020 advantage over
> Exomiser (+0.094, Holm p=0.002) and the hard-cohort margin over Exomiser (+0.152,
> Holm p=0.002). LOPO leaves the overlap-absent top-1 unchanged (0.858 → 0.858,
> McNemar p=1.0).

Committed result artifacts: `data/eval_1050/_results_summary.{json,md}`,
`_results_stratified.*`, `_results_recency.*`, and
`data/eval_1050_lopo_full/_lopo_*` (see `artifacts_manifest.tsv`).

