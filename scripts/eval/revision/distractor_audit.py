"""F11 --- what the distractor exclusion rule actually is, per candidate-list variant.

The manuscript said genes annotated to a case's causal disease are excluded from
its distractors. The two builders differ:

* standard (``scripts/cases/18_build_candidate_lists.py``) excludes only the causal
  gene symbol and draws 49 uniformly-random HGNC protein-coding genes;
* hard (``scripts/cases/18b_build_hard_candidates.py``) additionally excludes every
  gene whose ``genes_to_phenotype`` disease IDs intersect the case's disease IDs
  (exact OMIM-identifier match; no MONDO/OMIM equivalence mapping).

This counts, for both released variants, distractors annotated to the case's own
causal disease (the exclusion property) and distractors annotated to *any* disease
(why a distractor is a benchmark label, not a clinically proven negative).

Output: ``reports/p2_revision/f11_distractor_audit.json``. Deterministic.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
G2P = REPO / "data" / "Human_Phenotype_Ontology" / "genes_to_phenotype.txt"
VARIANTS = {
    "standard": REPO / "data" / "test_cases_1050" / "test_cases.jsonl",
    "hard": REPO / "data" / "test_cases_hard" / "test_cases_hard.jsonl",
}
OUT = REPO / "reports" / "p2_revision" / "f11_distractor_audit.json"


def main() -> None:
    gene_dis: dict[str, set[str]] = defaultdict(set)
    dis_gene: dict[str, set[str]] = defaultdict(set)
    with G2P.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if row["disease_id"]:
                gene_dis[row["gene_symbol"]].add(row["disease_id"])
                dis_gene[row["disease_id"]].add(row["gene_symbol"])

    payload: dict = {
        "question": "Are distractors annotated to the case's causal disease excluded, and how?",
        "annotation_source": "HPO genes_to_phenotype.txt v2026-02-16 (disease_id column)",
        "rule_by_variant": {
            "standard": "only the causal gene symbol is excluded (18_build_candidate_lists.py)",
            "hard": "causal gene + any gene sharing an OMIM disease id with the case "
            "(18b_build_hard_candidates.py)",
        },
        "variants": {},
    }
    for name, path in VARIANTS.items():
        cases = [json.loads(line) for line in path.open()]
        n_dist = n_same = n_any = 0
        cases_same = 0
        cases_disease_has_other_genes = 0
        for c in cases:
            dis = {d["id"] for d in c.get("diseases", [])}
            other = set().union(*(dis_gene.get(d, set()) for d in dis)) - {c["causal_gene"]}
            cases_disease_has_other_genes += bool(other)
            ds = [g for g in c["candidate_genes"] if g != c["causal_gene"]]
            same = [g for g in ds if gene_dis.get(g, set()) & dis]
            n_dist += len(ds)
            n_same += len(same)
            cases_same += bool(same)
            n_any += sum(1 for g in ds if gene_dis.get(g))
        payload["variants"][name] = {
            "n_cases": len(cases),
            "n_distractors": n_dist,
            "distractors_annotated_to_case_causal_disease": n_same,
            "cases_with_such_a_distractor": cases_same,
            "cases_whose_causal_disease_has_another_annotated_gene": cases_disease_has_other_genes,
            "distractors_annotated_to_any_disease": n_any,
            "share_annotated_to_any_disease": round(n_any / n_dist, 4),
            "case_disease_id_prefixes": dict(
                Counter(d["id"].split(":")[0] for c in cases for d in c.get("diseases", []))
            ),
        }
    OUT.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload["variants"], indent=1))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
