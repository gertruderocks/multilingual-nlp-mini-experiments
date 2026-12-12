"""Score the frozen Finnish Wikipedia retrieval pilot."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import sys

from build_retrieval_corpus import BACKGROUND, FIXTURE, SMOKE_REPORT, index_records, read_page, sha256
from extract_pilot_prose import extract_prose, folded, tokens
from make_query_triplets import recognized_analyses
from run_bm25_smoke_test import B, K1, BM25Index, CONDITIONS, check_scoring, evaluate, lemmatized_term
from sample_pilot import DUMP_NAME, PROJECT, SOURCE, verify_snapshot

MANIFEST = PROJECT / "retrieval" / "fiwiki-20261201-retrieval-corpus.json"
CUTOFF = 10


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def corpus_documents(manifest: dict):
    with BACKGROUND.open(encoding="utf-8") as stream:
        for line in stream:
            document = json.loads(line)
            if hashlib.sha256(document["prose"].encode("utf-8")).hexdigest() != document["body_sha256"]:
                raise ValueError(f"Background article body changed for {document['page_id']}")
            yield document["page_id"], document["prose"]

    _, boundaries = index_records(set(), collect_offsets=True)
    with (SOURCE / DUMP_NAME).open("rb") as archive:
        for document in manifest["target_pages"] + manifest["linked_competitor_pages"]:
            page_id = document["page_id"]
            page = read_page(archive, boundaries, (document["multistream_offset_bytes"], page_id))
            if (
                page.findtext("ns") != "0" or page.find("redirect") is not None
                or int(page.findtext("revision/id", "")) != document["revision_id"]
                or page.findtext("title") != document["title"]
            ):
                raise ValueError(f"Frozen article revision changed for {page_id}")
            prose = "\n\n".join(extract_prose(page.findtext("revision/text") or ""))
            if hashlib.sha256(prose.encode("utf-8")).hexdigest() != document["body_sha256"]:
                raise ValueError(f"Frozen article body changed for {page_id}")
            yield page_id, prose


def build_shared_indexes(manifest: dict) -> tuple[dict[str, BM25Index], int]:
    raw, lemmatized = BM25Index(), BM25Index()
    changed_tokens = 0
    for page_id, prose in corpus_documents(manifest):
        words = tokens(prose)
        surface = [folded(word) for word in words]
        lemmas = [lemmatized_term(word) for word in words]
        raw.add(page_id, surface)
        lemmatized.add(page_id, lemmas)
        changed_tokens += sum(a != b for a, b in zip(surface, lemmas, strict=True))
        if len(raw.lengths) % 150 == 0:
            print(f"Indexed {len(raw.lengths)} article bodies in both variants.", flush=True)
    if (
        sorted(raw.lengths) != manifest["corpus_page_ids"]
        or raw.lengths != lemmatized.lengths
        or len(raw.lengths) != manifest["summary"]["unique_corpus_pages"]
    ):
        raise ValueError("Indexed documents differ from the frozen shared corpus")
    raw.finalize()
    lemmatized.finalize()
    return {"raw_bm25": raw, "lemmatized_bm25": lemmatized}, changed_tokens


def reciprocal(rank: int | None) -> Fraction:
    return Fraction(1, rank) if rank is not None and rank <= CUTOFF else Fraction(0)


def query_normalization(word: str) -> str:
    analyses = [
        analysis for analysis in recognized_analyses(word)
        if not analysis.misc.get("Derivation") and not analysis.ufeats.get("Style")
    ]
    if not analyses:
        return "no_accepted_analysis"
    if lemmatized_term(word) != folded(word):
        return "changed_to_lemma"
    if any(len(analysis.lemmas) != 1 for analysis in analyses):
        return "multiple_lemmas_in_reading"
    lemmas = {folded(analysis.lemmas[0]) for analysis in analyses}
    if len(lemmas) > 1:
        return "ambiguous_lemma"
    return "retained_surface"


def add_diagnostics(results, fixture, manifest, indexes):
    by_id = {row["page_id"]: row for row in fixture["items"]}
    assignment = {row["target_page_id"]: row for row in manifest["target_competitors"]}
    for row in results:
        page_id = row["page_id"]
        related = assignment[page_id]
        row["is_disambiguation"] = related["target_is_disambiguation"]
        linked_ids = {item["page_id"] for item in related["linked_competitors"]}
        for condition, query in row["queries"].items():
            expected_lemma = by_id[page_id]["queries"][condition].get("lemma")
            query["normalization_status"] = query_normalization(query["word"])
            if expected_lemma:
                query["lemmatized_token_matches_reference_lemma"] = (
                    query["lemmatized_bm25"]["query_token"] == expected_lemma
                )
            for key, index in indexes.items():
                result = query[key]
                result["reciprocal_rank_at_10"] = float(reciprocal(result["target_rank_worst"]))
                matching = index.postings.get(result["query_token"], {})
                result["matching_linked_competitors"] = len(linked_ids.intersection(matching))


def summarize(rows: list[dict]) -> dict:
    summary = {}
    for condition in CONDITIONS:
        queries = [row["queries"][condition] for row in rows]
        counts = {}
        for key in ("raw_bm25", "lemmatized_bm25"):
            results = [query[key] for query in queries]
            ranks = [result["target_rank_worst"] for result in results]
            mrr = sum(map(reciprocal, ranks), Fraction(0)) / len(queries)
            counts[key] = {
                "mrr_at_10": float(mrr),
                "hits_at_1": sum(rank == 1 for rank in ranks),
                "hits_at_10": sum(rank is not None and rank <= CUTOFF for rank in ranks),
                "positive_target_scores": sum(rank is not None for rank in ranks),
                "queries_with_a_matching_linked_competitor": sum(
                    result["matching_linked_competitors"] > 0 for result in results
                ),
                "queries_with_only_one_matching_document": sum(
                    result["matching_documents"] == 1 for result in results
                ),
            }
        comparison = [
            reciprocal(query["lemmatized_bm25"]["target_rank_worst"])
            - reciprocal(query["raw_bm25"]["target_rank_worst"])
            for query in queries
        ]
        summary[condition] = {
            "targets": len(queries),
            **counts,
            "paired_mrr_at_10_gain": float(sum(comparison, Fraction(0)) / len(queries)),
            "improved": sum(value > 0 for value in comparison),
            "tied": sum(value == 0 for value in comparison),
            "worsened": sum(value < 0 for value in comparison),
            "query_normalization": dict(sorted(Counter(query["normalization_status"] for query in queries).items())),
        }
    return summary


def main() -> None:
    check_scoring()
    verify_snapshot()
    manifest = read_json(MANIFEST)
    fixture = read_json(FIXTURE)
    inputs = {path.name: sha256(path) for path in (FIXTURE, BACKGROUND, SMOKE_REPORT)}
    if inputs != manifest["input_sha256"]:
        raise ValueError("A frozen scoring input changed")
    if manifest["snapshot"] != fixture["snapshot"] or manifest["protocol"]["primary_metric"] != "MRR@10":
        raise ValueError("Snapshot or primary metric differs from the frozen experiment")
    if manifest["protocol"]["bm25"] != {"k1": K1, "b": B}:
        raise ValueError("Scoring parameters differ from the frozen experiment")
    for package, expected in fixture["method"]["dependencies"].items():
        if version(package) != expected:
            raise ValueError(f"Pinned dependency version changed for {package}")
    target_keys = ("page_id", "title", "revision_id", "body_sha256")
    if [tuple(item[key] for key in target_keys) for item in fixture["items"]] != [
        tuple(item[key] for key in target_keys) for item in manifest["target_pages"]
    ]:
        raise ValueError("Query targets differ from the frozen corpus")

    indexes, changed_tokens = build_shared_indexes(manifest)
    results = evaluate(fixture["items"], indexes)
    add_diagnostics(results, fixture, manifest, indexes)
    primary = summarize(results)
    report = {
        "purpose": "Raw and lemmatized BM25 on the frozen Finnish Wikipedia self-retrieval pilot",
        "snapshot": manifest["snapshot"],
        "input_sha256": {**inputs, MANIFEST.name: sha256(MANIFEST)},
        "protocol": manifest["protocol"],
        "corpus": {
            **manifest["summary"],
            "token_instances": sum(indexes["raw_bm25"].lengths.values()),
            "token_instances_changed_by_lemmatization": changed_tokens,
        },
        "summary": {
            "all_targets": primary,
            "disambiguation_targets": summarize([row for row in results if row["is_disambiguation"]]),
            "other_targets": summarize([row for row in results if not row["is_disambiguation"]]),
        },
        "paired_gain_inflection_minus_nonword": (
            primary["finnish_inflection"]["paired_mrr_at_10_gain"]
            - primary["matched_nonword"]["paired_mrr_at_10_gain"]
        ),
        "results": results,
    }
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(json.dumps(primary, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
