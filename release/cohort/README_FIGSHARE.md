# Stratified Rare-Disease Benchmark Cohort (n=1,047) — Data Descriptor

**Title.** A Stratified Rare-Disease Benchmark Cohort for Literature-Based
Causal Gene Prioritisation (n=1,047)

**Author.** Johanna Angulo (Universidad Europea de Madrid)

**Figshare item type.** Dataset · **License.** CC BY 4.0 · **Version.** v1.0 (n=1,047)

**DOI (this dataset).** `10.6084/m9.figshare.32814449`

## Summary

A deterministic, reproducible benchmark of **1,047 rare-disease cases** for
evaluating *literature-based* causal gene prioritisation. Each case pairs a
patient phenotype profile (Human Phenotype Ontology terms) with a 50-gene
candidate list (1 causal + 49 distractor genes) and the true causal gene,
sampled across four operational MONDO-derived disease strata. Derived from the
GA4GH Phenopacket Store v0.1.26 by a seeded, version-pinned pipeline, so the
cohort regenerates exactly from public inputs.

The cohort additionally ships two **case-level metadata sidecars**: per-case
annotation-overlap flags (whether a case's source
publication is cited by `phenotype.hpoa` for the causal gene) and source
publication dates (for recency stratification).

## Provenance

| Input | Pinned version | License |
|---|---|---|
| GA4GH Phenopacket Store | **v0.1.26** (released 2026-01-13) | CC BY 4.0 |
| MONDO Disease Ontology (categorisation) | v2026-03-03 | CC BY 4.0 |
| HGNC complete set (distractor gene pool) | 2026-04-07 | open (EBI/HGNC) |
| HPO `phenotype.hpoa` (overlap flag) | v2026-02-16 | open (HPO) |

- **Random seed:** 42 (`RANDOM_SEED`); distractor sampling uses a per-case derived
  seed `blake2b(global_seed, case_id)` so individual cases regenerate independently.
- **Sampling:** disproportionate stratified — 250 developmental + 300 immunological
  + 250 metabolic + 247 neurological (immunological oversampled for subgroup power).
- **Sampling design and weights.** The four strata were drawn at very different
  rates, so **unweighted pooling over the cohort estimates a design-defined
  quantity, not a population one**. Report per-category metrics as the primary
  per-domain result; for a single cohort-level number, compute a stratum-weighted
  estimate using the inclusion probabilities below.

  | Category | Eligible pool | Drawn | Analytic cohort | Inclusion prob. | Design weight |
  |---|---|---|---|---|---|
  | Developmental | 464 | 250 | 250 | 0.539 | 1.86 |
  | Immunological | 390 | 300 | 300 | 0.769 | 1.30 |
  | Metabolic | 672 | 250 | 250 | 0.372 | 2.69 |
  | Neurological | 3,144 | 250 | 247 | 0.0795 | 12.58 |
  | **Total** | **4,670** | **1,050** | **1,047** | — | — |

  The inclusion probability is the number **drawn** divided by the eligible
  pool, since the draw defines the design. Three neurological cases were removed
  after sampling because their causal genes are not protein-coding; that removal
  did not condition on the draw, so the design weight for a retained neurological
  case is unchanged at 3,144/250 ≈ 12.58. The analytic cohort therefore
  represents the protein-coding subset of each eligible pool, whose neurological
  size we estimate at 247 × (3,144/250) ≈ 3,106. These values are **not** stored
  as a field in `test_cases.jsonl`; they are properties of the stratum, joinable
  on `category`.
- **Clustered cases.** The 1,047 cases derive from **415 unique source
  publications** (median 1, mean 2.5, max 42 cases per publication). Cases sharing
  a publication are not independent — they share a source, frequently a causal
  gene, and by construction an `annotation_overlap` flag. Cluster confidence
  intervals and significance tests on the source PMID (encoded in `case_id`); a
  publication-level bootstrap is recommended over resampling cases. Per-stratum
  unique-publication counts are in `clustering_stats.json` (included in this deposit).
- **Retrieval-index check (not an eligibility filter).** Each sampled case was
  screened for ≥5 distinct PMC OA articles among the top-100 hybrid-retrieval hits
  for its causal gene. **All 1,050 sampled cases passed and none was excluded or
  replaced** (`05_validated_stats.json`), so cohort membership depends only on the
  pinned inputs and the seed, not on the state of the retrieval index.
- **Pipeline:** stages 13–20 (`scripts/cases/`) of the methods/foundation
  release — see *How to regenerate*.

## Files

| File | Rows | What |
|---|---:|---|
| **`test_cases.jsonl`** | 1,047 | **Canonical cohort** — one JSON object per case (schema below). SHA-256 pinned in `test_cases_manifest.json`. |
| `06_with_candidates.jsonl` | 1,047 | Pre-finalisation record with extra provenance fields (`subject_id`, `mondo_ids`, `interpretations`, `category_resolution`, `source_path`, `n_candidates`). |
| `05_validated.jsonl` | 1,050 | Sampled cases after the retrieval-index check (all 1,050 passed; nothing excluded). |
| `04_sampled.jsonl` | 1,050 | Stratified sample before validation. |
| `03_categorized.jsonl` | 4,670 | Eligible cases assigned to a MONDO category. |
| `02_eligible.jsonl` | 6,382 | Cases passing inclusion/exclusion (≥3 HPO terms, single causal gene). |
| `01_all_phenopackets.jsonl` | 9,588 | All loaded phenopackets (raw provenance root). |
| `annotation_overlap.json` | — | Per-case annotation-overlap flags + `meta` (cohort overlap rate). |
| `pmid_dates.json` | — | Source-publication dates per PMID + `meta` (recency stratification input). |
| `test_cases_manifest.json` | — | Build manifest: pinned versions, seed, category distribution, SHA-256 + byte size of `test_cases.jsonl`. |
| `05_validated_stats.json` | — | Validation statistics (pass/fail/replacements). |
| `MANIFEST.tsv` | — | Provenance + SHA-256 of the pinned upstream sources. |
| `CHECKSUMS.sha256` | — | SHA-256 of every file in this bundle (verify with `sha256sum -c`). |
| `LICENSE` | — | CC BY 4.0 dataset license (machine-discoverable; SPDX `CC-BY-4.0`). |

The 01–06 staged files are included for full provenance/transparency; **most reusers
need only `test_cases.jsonl`** plus the two sidecars.

## Data dictionary — `test_cases.jsonl`

| Field | Type | Description |
|---|---|---|
| `case_id` | string | Stable ID, `"{CAUSAL_GENE}:{phenopacket_id}"` (e.g. `AAGAB:PMID_24573067_CASE_REPORT`). |
| `category` | string | One of `developmental` \| `immunological` \| `metabolic` \| `neurological`. |
| `hpo_terms` | list[string] | Patient phenotype as HPO term IDs (`HP:NNNNNNN`), ≥3 per case. |
| `diseases` | list[object] | Associated disease(s): `{ "id": "OMIM:NNNNNN", "label": str }`. |
| `causal_gene` | string | HGNC symbol of the true causal gene (the prediction target). |
| `candidate_genes` | list[string] | 50 HGNC symbols: the causal gene + 49 seeded distractors. This is the input list to rank. |
| `causal_gene_index_in_candidates` | int | 0-based index of `causal_gene` within `candidate_genes` (ground-truth position). |
| `pmc_article_count` | int | Distinct PMC OA articles among the **top-100** hybrid-retrieval hits for the causal-gene symbol. Bounded above by 100. It is **not** a count of articles mentioning the gene — the symbol need not appear in the retrieved text — and **not** a measure of corpus coverage; read it as retrieval-result diversity. |
| `source_phenopacket` | string | Relative path to the source phenopacket JSON within Phenopacket Store v0.1.26. |

**Sidecars.** `annotation_overlap.json` and `pmid_dates.json` are objects with a
`meta` block (cohort-level counts) plus per-case entries keyed by `case_id` /
source PMID; see their `meta` for field definitions. The `meta.hpoa_source` in
`annotation_overlap.json` records the local generation path (benign provenance,
no secret).

## License

**CC BY 4.0.** Derived from the GA4GH Phenopacket Store (CC BY 4.0); annotated with
HPO/MONDO/HGNC (open / CC BY). Reuse freely **with attribution** (cite below).

## Recommended citation

```bibtex
@dataset{angulo2026rd_cohort,
  author    = {Angulo, Johanna},
  title     = {A Stratified Rare-Disease Benchmark Cohort for Literature-Based
               Causal Gene Prioritisation (n=1,047)},
  year      = {2026},
  publisher = {Figshare},
  version   = {v1.0},
  doi       = {10.6084/m9.figshare.32814449},
  note      = {Derived from GA4GH Phenopacket Store v0.1.26; CC BY 4.0.}
}
```

## How to regenerate (verify reproducibility)

The cohort is fully reproducible from public inputs + the methods/foundation code:

```bash
# Methods/foundation release (its own DOI / repo), stages 13-20:
python scripts/cases/13_load_phenopackets.py        # Phenopacket Store v0.1.26
python scripts/cases/14_apply_inclusion_exclusion.py
python scripts/cases/15_categorize_by_mondo.py
python scripts/cases/16_stratified_sample.py \
  --per-category-target developmental=250,immunological=300,metabolic=250,neurological=250
python scripts/cases/17_validate_pmc_coverage.py
python scripts/cases/18_build_candidate_lists.py    # seed 42
python scripts/cases/19_finalize_test_cases.py
python scripts/cases/20_validate_test_cases.py
```

The stratified sample draws **1,050** cases (250/300/250/**250**); the final
cohort is **1,047** because stage 18 automatically drops three neurological
cases whose causal gene is non-protein-coding (two `RNU4-2`, one `RNU2-2`) and
therefore outside the HGNC protein-coding distractor pool. This is expected — do
not pass `neurological=247` to stage 16.

Verify your `test_cases.jsonl` against `test_cases_manifest.json`, which carries
two digests:

- `sha256` (`c355b800e53e5347…`) covers the **full** canonical file, including the
  index-derived `pmc_article_count`. It reproduces only against the same
  retrieval index.
- `sha256_core` (`203a2fa45c1e85d3…`) covers the same records with
  `pmc_article_count` removed. **This is the digest to check** if you rebuilt
  from the pinned files alone: a rebuild on different hardware may return
  slightly different values for that one descriptor, because dense embeddings are
  computed in half precision on GPU. The descriptor enters no metric and no
  inclusion decision, so the core digest is what certifies the benchmark.

Stage 17 above applies a coverage check (≥ 5 distinct PMC OA articles for the
causal-gene symbol) with replacement from the same category. On this cohort it
excluded nothing: `initial_fail = 0`, `replacements_made = 0`
(`05_validated_stats.json`), and the lowest count in the released cohort is 24.
The cohort is therefore the one obtainable from the pinned files alone.

Methods/foundation code DOI: `10.6084/m9.figshare.32814491`.

## Known limitations

- A **curated/derived** benchmark (selection + seeded distractor sampling), not
  primary clinical data — appropriate as a reproducible evaluation set, not a
  population sample.
- Cohort **annotation-overlap rate ≈ 73%** (765/1,047): for many cases the source
  publication is cited by `phenotype.hpoa` for the causal gene. The
  `annotation_overlap.json` flag lets you evaluate on the **overlap-absent**
  subset — recommended for a *fairer* comparison against curated tools. Absence of
  detected overlap lowers, but does not eliminate, leakage risk; it is not a claim
  of unbiased or leakage-free evaluation.
- One causal gene per case; distractors are protein-coding HGNC genes.

## Related materials (Figshare metadata)

These are the relations declared on the Figshare item (relation type · identifier
type · identifier):

| Relation type | Identifier type | Identifier |
|---|---|---|
| Is derived from | URL | `https://github.com/monarch-initiative/phenopacket-store` (GA4GH Phenopacket Store v0.1.26) |
| Is supplemented by | DOI | `10.6084/m9.figshare.32814491` (build-recipe / methods item) |
| Is referenced by | DOI | `10.5281/zenodo.22182322` (Zenodo) (system evaluated on this cohort) |
| Is supplemented by | URL | `https://github.com/Jangulo7/geno_agent` (source-code repository) |

## Relationship to the associated papers

- This **dataset** is the citable benchmark; it is system-agnostic and reports no tool comparisons.
- **Methods / foundation** (corpus + index build recipe, ontology provenance) is a
  separate release/item: `10.6084/m9.figshare.32814491`.
- **GenoAgent system** (an agentic-RAG system evaluated on this cohort — a separate paper): `10.5281/zenodo.22182322` (Zenodo).
- A separate variant-interpretation safety benchmark (different repository) reuses
  the shared foundation by DOI.
