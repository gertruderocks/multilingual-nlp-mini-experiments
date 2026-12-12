"""Compare dense article retrieval with the saved BM25 ranks from experiment #1."""

from __future__ import annotations

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import platform

import numpy as np

from encode import (
    ASSET_HASHES, MODEL_REPOS, MODEL_REVISIONS, load_encoder, load_tokenizers, passage_vectors, query_vectors,
    token_pieces,
)
from inputs import BASELINES, CONDITIONS, INPUT_SHA256, load_baseline, load_corpus
from score_retrieval import CUTOFF, reciprocal

DENSE = "multilingual_e5_small"
METHODS = (*BASELINES, DENSE)
SCORE_DECIMALS = 6
TOKENIZER_CONDITIONS = ("exact_title", "finnish_inflection")


def dense_ranking(target_id: int, passage_page_ids: list[int], similarities: np.ndarray) -> dict:
    best_scores = {}
    for page_id, similarity in zip(passage_page_ids, similarities, strict=True):
        score = round(float(similarity), SCORE_DECIMALS)
        best_scores[page_id] = max(score, best_scores.get(page_id, -float("inf")))

    target_score = best_scores[target_id]
    by_rank = sorted(best_scores.items(), key=lambda item: (-item[1], item[0]))
    return {
        "target_rank_best": 1 + sum(score > target_score for score in best_scores.values()),
        "target_rank_worst": sum(score >= target_score for score in best_scores.values()),
        "target_cosine": target_score,
        "top_10": [{"page_id": page_id, "cosine": score} for page_id, score in by_rank[:CUTOFF]],
    }


def compare(rows: list[dict], tokenizers: dict, passage_page_ids: list[int], similarities: np.ndarray) -> list[dict]:
    results = []
    for i, row in enumerate(rows):
        queries = {}
        for j, condition in enumerate(CONDITIONS):
            original = row["queries"][condition]
            word = original["word"]
            query = {"word": word}
            query.update({
                name: {
                    "query_token": original[name]["query_token"],
                    "target_rank_worst": original[name]["target_rank_worst"],
                }
                for name in BASELINES
            })
            query[DENSE] = dense_ranking(row["page_id"], passage_page_ids, similarities[i * len(CONDITIONS) + j])
            if condition in TOKENIZER_CONDITIONS:
                query["pieces"] = {name: token_pieces(tokenizer, word) for name, tokenizer in tokenizers.items()}
            queries[condition] = query
        results.append({
            "page_id": row["page_id"],
            "title": row["title"],
            "revision_id": row["revision_id"],
            "queries": queries,
        })
    return results


def summarize_ranks(rows: list[dict]) -> dict:
    summary = {}
    for condition in CONDITIONS:
        queries = [row["queries"][condition] for row in rows]
        rates = {}
        metrics = {}
        for method in METHODS:
            ranks = [query[method]["target_rank_worst"] for query in queries]
            rates[method] = [reciprocal(rank) for rank in ranks]
            metrics[method] = {
                "mrr_at_10": float(sum(rates[method]) / len(queries)),
                "hits_at_1": ranks.count(1),
                "hits_at_10": sum(rank is not None and rank <= CUTOFF for rank in ranks),
            }
        paired = {}
        for baseline in BASELINES:
            differences = [dense - lexical for dense, lexical in zip(rates[DENSE], rates[baseline], strict=True)]
            paired[baseline] = {
                "higher_rr_at_10": sum(delta > 0 for delta in differences),
                "same_rr_at_10": differences.count(0),
                "lower_rr_at_10": sum(delta < 0 for delta in differences),
                "mean_rr_at_10_change": float(sum(differences) / len(queries)),
            }
        summary[condition] = {"queries": len(queries), **metrics, "dense_vs_bm25": paired}
    return summary


def summarize_pieces(rows: list[dict], tokenizers: dict) -> dict:
    summary = {}
    for name in tokenizers:
        titles = [len(row["queries"]["exact_title"]["pieces"][name]) for row in rows]
        inflections = [len(row["queries"]["finnish_inflection"]["pieces"][name]) for row in rows]
        differences = [inflected - title for title, inflected in zip(titles, inflections, strict=True)]
        summary[name] = {
            "title_pieces": sum(titles),
            "inflected_pieces": sum(inflections),
            "inflected_more_pieces": sum(delta > 0 for delta in differences),
            "inflected_same_pieces": differences.count(0),
            "inflected_fewer_pieces": sum(delta < 0 for delta in differences),
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True, help="Directory of the pinned model and tokenizer files")
    parser.add_argument("--output", type=Path, required=True, help="New JSON results file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("the output file already exists")

    rows, manifest = load_baseline()
    corpus = load_corpus(manifest)
    print(f"Verified {len(corpus)} article bodies and {len(rows) * len(CONDITIONS)} queries.", flush=True)

    tokenizers = load_tokenizers(args.assets)
    encoder = load_encoder(args.assets)
    query_words = [row["queries"][condition]["word"] for row in rows for condition in CONDITIONS]
    queries = query_vectors(encoder, tokenizers["e5"], query_words)
    passages, passage_page_ids, body_counts = passage_vectors(encoder, tokenizers["e5"], corpus)
    if len(passages) != len(passage_page_ids) or len(queries) != len(query_words):
        raise ValueError("Embeddings do not match their inputs")
    if not np.isfinite(queries).all() or not np.isfinite(passages).all():
        raise ValueError("An embedding contains a nonfinite value")

    results = compare(rows, tokenizers, passage_page_ids, queries @ passages.T)
    windows_by_page = Counter(passage_page_ids)
    report = {
        "snapshot": manifest["snapshot"],
        "input_sha256": INPUT_SHA256,
        "models": {
            name: {"repository": MODEL_REPOS[name], "revision": rev, "asset_hashes": ASSET_HASHES[name]}
            for name, rev in MODEL_REVISIONS.items()
        },
        "runtime": {
            "python": platform.python_version(),
            "platform": f"{platform.system()} {platform.machine()}",
            "packages": {name: version(name) for name in ("numpy", "torch", "transformers", "tokenizers", "safetensors")},
        },
        "corpus": {
            "pages": len(corpus),
            "passages": len(passages),
            "multi_passage_pages": sum(count > 1 for count in windows_by_page.values()),
            "article_windows": [
                {"page_id": page_id, "body_tokens": count, "passages": windows_by_page[page_id]}
                for (page_id, _), count in zip(corpus, body_counts, strict=True)
            ],
        },
        "tokenization": summarize_pieces(results, tokenizers),
        "rankings": summarize_ranks(results),
        "results": results,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Wrote tokenization and rank comparisons for {len(query_words)} queries to {args.output}.", flush=True)


if __name__ == "__main__":
    main()
