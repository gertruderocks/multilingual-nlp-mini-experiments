"""Rank Finnish help articles with expanded BM25 and multilingual E5-small."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter_ns

EXPERIMENTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(EXPERIMENTS / directory)
    for directory in (
        "02-fiwiki-query-expansion",
        "01-fiwiki-retrieval/work",
        "01-fiwiki-retrieval/retrieval",
        "04-fiwiki-tokenization-dense",
    )
]

lexical_import_start = perf_counter_ns()
from compare import expansion_terms
from extract_pilot_prose import tokens
from make_query_triplets import recognized_analyses
from run_bm25_smoke_test import B, K1, BM25Index, lemmatized_term

LEXICAL_IMPORT_NS = perf_counter_ns() - lexical_import_start
dense_import_start = perf_counter_ns()
import numpy as np

from encode import (
    CPU_THREADS, MODEL_REPOS, MODEL_REVISIONS, MODEL_WEIGHTS, load_encoder,
    load_tokenizers, passage_vectors, query_vectors,
)

DENSE_IMPORT_NS = perf_counter_ns() - dense_import_start
TOP_K = 5
METHODS = ("expanded_bm25", "e5")


def read_records(path: Path, fields: tuple[str, ...]) -> list[dict[str, str]]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path} must contain a nonempty JSON array")
    seen_ids = set()
    for row in rows:
        if not isinstance(row, dict) or any(
            not isinstance(row.get(field), str) or not row[field].strip() for field in ("id", *fields)
        ):
            raise ValueError(f"{path} rows must contain nonempty string fields {('id', *fields)}")
        if row["id"] in seen_ids:
            raise ValueError(f"Duplicate ID in {path}: {row['id']}")
        seen_ids.add(row["id"])
    return rows


def expanded_scores(index: BM25Index, query: str) -> dict[int, float]:
    """Add each distinct query token's best BM25 score per article."""
    scores = defaultdict(float)
    for word in dict.fromkeys(tokens(query)):
        group = defaultdict(float)
        for alternative in expansion_terms(word):
            for page, score in index.term_scores(alternative).items():
                group[page] = max(group[page], score)
        for page, score in group.items():
            scores[page] += score
    return scores


def top_ranks(scores: dict[int, float], doc_ids: list[str]) -> list[dict[str, str | float]]:
    # Integer indices follow document ID order, making the tie rule stable.
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [{"doc_id": doc_ids[page], "score": score} for page, score in ranked[:TOP_K]]


def latency_stats(samples_ns: list[int]) -> dict:
    ordered = sorted(samples_ns)
    return {
        "calls": len(ordered),
        "p50_ms": median(ordered) / 1e6,
        "p95_ms": ordered[ceil(0.95 * len(ordered)) - 1] / 1e6,
    }


def json_size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--queries", required=True, type=Path)
    parser.add_argument("--assets", required=True, type=Path, help="Experiment #4 pinned model data directory")
    parser.add_argument("--rankings", required=True, type=Path)
    parser.add_argument("--timings", required=True, type=Path)
    parser.add_argument("--repetitions", type=int, default=12, help="Timed runs per query and method")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    if args.rankings.resolve() == args.timings.resolve() or any(path.exists() for path in (args.rankings, args.timings)):
        parser.error("--rankings and --timings must point to separate new files")

    docs = sorted(read_records(args.corpus, ("title", "text")), key=lambda doc: doc["id"])
    queries = read_records(args.queries, ("query",))
    doc_ids = [doc["id"] for doc in docs]
    corpus = [(i, f"{doc['title']}\n\n{doc['text']}") for i, doc in enumerate(docs)]

    start = perf_counter_ns()
    index = BM25Index()
    for page, text in corpus:
        index.add(page, [lemmatized_term(word) for word in tokens(text)])
    index.finalize()
    lexical_build_ns = perf_counter_ns() - start

    start = perf_counter_ns()
    tokenizer = load_tokenizers(args.assets)["e5"]
    model = load_encoder(args.assets)
    dense_load_ns = perf_counter_ns() - start

    start = perf_counter_ns()
    passages, pages, _ = passage_vectors(model, tokenizer, corpus)
    passage_pages = np.asarray(pages, dtype=np.intp)
    if not np.isfinite(passages).all():
        raise ValueError("E5 generated a nonfinite passage embedding")
    dense_build_ns = perf_counter_ns() - start

    def lexical_rank(query: str) -> list[dict]:
        return top_ranks(expanded_scores(index, query), doc_ids)

    def dense_rank(query: str) -> list[dict]:
        vector = query_vectors(model, tokenizer, [query])[0]
        similarities = passages @ vector
        if not np.isfinite(similarities).all():
            raise ValueError("E5 generated a nonfinite similarity score")
        best = np.full(len(docs), -np.inf, dtype=passages.dtype)
        np.maximum.at(best, passage_pages, similarities)
        scores = {page: round(float(score), 6) for page, score in enumerate(best)}
        return top_ranks(scores, doc_ids)

    rankers = {"expanded_bm25": lexical_rank, "e5": dense_rank}
    clear_cache = {
        "expanded_bm25": recognized_analyses.cache_clear,
        # The pinned tokenizer's Unigram model exposes its token cache here.
        "e5": tokenizer.backend_tokenizer.model._clear_cache,
    }
    output = [{"query_id": query["id"], "ranks": {}} for query in queries]
    for query, row in zip(queries, output, strict=True):
        for method in METHODS:
            clear_cache[method]()
            row["ranks"][method] = rankers[method](query["query"])

    def timed_calls(*, reset_caches: bool) -> dict:
        samples_ns = {method: [] for method in METHODS}
        for repetition in range(args.repetitions):
            for i, query in enumerate(queries):
                order = METHODS if (i + repetition) % 2 == 0 else METHODS[::-1]
                for method in order:
                    if reset_caches:
                        clear_cache[method]()
                    start = perf_counter_ns()
                    ranked = rankers[method](query["query"])
                    samples_ns[method].append(perf_counter_ns() - start)
                    if ranked != output[i]["ranks"][method]:
                        raise ValueError(f"Repeated {method} ranking changed for {query['id']}")
        return {method: latency_stats(samples_ns[method]) for method in METHODS}

    cleared_cache_latency = timed_calls(reset_caches=True)
    for query in queries:
        for rank in rankers.values():
            rank(query["query"])
    retained_cache_latency = timed_calls(reset_caches=False)

    timings = {
        "environment": {
            "python": platform.python_version(), "system": platform.system(), "machine": platform.machine(),
            "packages": {name: version(name) for name in ("pyomorfi", "kfst", "numpy", "torch", "transformers", "tokenizers")},
            "e5_torch_cpu_threads": CPU_THREADS,
        },
        "inputs": {
            "articles": len(docs), "queries": len(queries), "top_k": TOP_K,
            "corpus_sha256": sha256(args.corpus.read_bytes()).hexdigest(),
            "queries_sha256": sha256(args.queries.read_bytes()).hexdigest(),
        },
        "expanded_bm25": {
            "k1": K1, "b": B, "import_and_analyzer_load_ms": LEXICAL_IMPORT_NS / 1e6,
            "build_ms": lexical_build_ns / 1e6,
            "index_payload_bytes": json_size({
                "doc_ids": doc_ids, "lengths": index.lengths, "postings": index.postings,
            }),
        },
        "e5": {
            "model": MODEL_REPOS["e5"], "revision": MODEL_REVISIONS["e5"], "import_ms": DENSE_IMPORT_NS / 1e6,
            "verified_assets_and_model_load_ms": dense_load_ns / 1e6,
            "build_ms": dense_build_ns / 1e6,
            "passages": len(passages), "dimensions": passages.shape[1],
            "vector_dtype": str(passages.dtype), "vector_matrix_bytes": passages.nbytes,
            "index_payload_bytes": passages.nbytes + json_size({
                "doc_ids": doc_ids, "passage_pages": pages, "shape": passages.shape,
            }),
            "model_weights_bytes": (args.assets / "e5" / MODEL_WEIGHTS).stat().st_size,
        },
        "online": {
            "repetitions_per_query": args.repetitions,
            "warmups_per_query": 1,
            "cleared_token_cache_latency_ms": cleared_cache_latency,
            "retained_token_cache_latency_ms": retained_cache_latency,
        },
    }
    for path, data in ((args.rankings, output), (args.timings, timings)):
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")


if __name__ == "__main__":
    main()
