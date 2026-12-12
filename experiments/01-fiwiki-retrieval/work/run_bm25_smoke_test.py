from __future__ import annotations

from collections import Counter, defaultdict
from functools import cache
import importlib.metadata
import json
import math
from pathlib import Path
from statistics import mean
from sys import argv

from build_bm25_corpus import EXPANSION, TRIPLETS
from extract_pilot_prose import folded, tokens
from make_query_triplets import recognized_analyses
from sample_pilot import WORK
from screen_additional_articles import fingerprint

CORPUS = WORK / "fiwiki-20261201-bm25-corpus.jsonl"
K1 = 1.2
B = 0.75
CONDITIONS = ("exact_title", "finnish_inflection", "matched_nonword")


@cache
def lemmatized_term(word: str) -> str:
    surface = folded(word)
    if not surface.isalpha():
        return surface
    analyses = [
        analysis for analysis in recognized_analyses(word)
        if not analysis.misc.get("Derivation") and not analysis.ufeats.get("Style")
    ]
    if not analyses or any(len(analysis.lemmas) != 1 for analysis in analyses):
        return surface
    lemmas = {folded(analysis.lemmas[0]) for analysis in analyses}
    if len(lemmas) != 1:
        return surface
    lemma, = lemmas
    return lemma if lemma.isalpha() else surface


class BM25Index:
    def __init__(self) -> None:
        self.postings = defaultdict(dict)
        self.lengths = {}

    def add(self, page_id: int, terms: list[str]) -> None:
        if page_id in self.lengths or not terms:
            raise ValueError("An index document must be unique and nonempty")
        self.lengths[page_id] = len(terms)
        for word, count in Counter(terms).items():
            self.postings[word][page_id] = count

    def finalize(self) -> None:
        self.average_length = mean(self.lengths.values())

    def term_scores(self, term: str) -> dict[int, float]:
        frequencies = self.postings.get(term, {})
        df = len(frequencies)
        idf = math.log1p((len(self.lengths) - df + 0.5) / (df + 0.5))
        return {
            page: idf * freq * (K1 + 1) / (
                freq + K1 * (1 - B + B * self.lengths[page] / self.average_length)
            )
            for page, freq in frequencies.items()
        }

    def run(self, query: str, target: int) -> dict:
        if target not in self.lengths:
            raise ValueError(f"Target is missing from the index: {target}")
        frequencies = self.postings.get(query, {})
        scores = self.term_scores(query)
        score = scores.get(target, 0.0)
        best_rank, worst_rank = None, None
        if score > 0:
            best_rank = 1 + sum(value > score for value in scores.values())
            worst_rank = sum(value >= score for value in scores.values())
        return {
            "query_token": query,
            "matching_documents": len(frequencies),
            "target_token_occurrences": frequencies.get(target, 0),
            "target_score": score,
            "target_rank_best": best_rank,
            "target_rank_worst": worst_rank,
        }


def check_scoring() -> None:
    test = BM25Index()
    test.add(1, ["talo", "ovi"])
    test.add(2, ["talo", "koti"])
    test.add(3, ["talo", "talo"])
    test.add(4, ["koti", "ovi"])
    test.finalize()
    tied = test.run("talo", 1)
    if (tied["target_rank_best"], tied["target_rank_worst"]) != (2, 3):
        raise ValueError("BM25 tie check failed")
    if test.run("talo", 4)["target_rank_worst"] is not None:
        raise ValueError("A zero-score article received a rank")
    if test.run("absent", 1)["matching_documents"] != 0:
        raise ValueError("An absent term produced results")


def build_indexes(expected_count: int, targets: dict[int, tuple[int, str]]) -> tuple[dict, int]:
    raw = BM25Index()
    lemmatized = BM25Index()
    seen_targets = set()
    changed_tokens = 0
    with CORPUS.open(encoding="utf-8") as stream:
        for count, line in enumerate(stream, 1):
            doc = json.loads(line)
            page_id = doc["page_id"]
            if page_id in targets:
                if targets[page_id] != (doc["revision_id"], doc["body_sha256"]):
                    raise ValueError(f"Corpus target does not match the triplet: {page_id}")
                seen_targets.add(page_id)
            split = tokens(doc["prose"])
            surface = [folded(token) for token in split]
            lemmas = [lemmatized_term(token) for token in split]
            changed_tokens += sum(a != b for a, b in zip(surface, lemmas, strict=True))
            raw.add(page_id, surface)
            lemmatized.add(page_id, lemmas)
            if count % 125 == 0:
                print(f"Indexed {count} of {expected_count} article bodies.", flush=True)
    if raw.lengths != lemmatized.lengths or len(raw.lengths) != expected_count:
        raise ValueError("The BM25 indexes do not contain the same documents and token counts")
    if seen_targets != targets.keys():
        raise ValueError("An expected pinned target was not indexed")
    raw.finalize()
    lemmatized.finalize()
    return {"raw_bm25": raw, "lemmatized_bm25": lemmatized}, changed_tokens


def evaluate(triplets: list[dict], indexes: dict) -> list[dict]:
    results = []
    for item in triplets:
        page_id = item["page_id"]
        queries = {}
        for condition in CONDITIONS:
            query = item["queries"][condition]
            raw_tokens = tokens(query["word"])
            if len(raw_tokens) != 1:
                raise ValueError("Smoke test expects one-token query triplets")
            word, = raw_tokens
            raw_result = indexes["raw_bm25"].run(folded(word), page_id)
            lemma_result = indexes["lemmatized_bm25"].run(lemmatized_term(word), page_id)
            if raw_result["target_token_occurrences"] != query["body_token_occurrences"]:
                raise ValueError(f"Raw BM25 body occurrence disagrees with the fixture: {page_id}")
            queries[condition] = {
                "word": query["word"], "raw_bm25": raw_result, "lemmatized_bm25": lemma_result
            }
        results.append({
            "page_id": page_id,
            "revision_id": item["revision_id"],
            "revision_url": item["revision_url"],
            "title": item["title"],
            "queries": queries,
        })
    return results


def summarize(results: list[dict], indexes: dict) -> dict:
    totals = {}
    for index_name in indexes:
        counts = {}
        for condition in CONDITIONS:
            ranks = [item["queries"][condition][index_name]["target_rank_worst"] for item in results]
            visible_ranks = [rank for rank in ranks if rank is not None]
            counts[condition] = {
                "queries": len(ranks),
                "positive_target_score": len(visible_ranks),
                "hits_at_1": sum(rank <= 1 for rank in visible_ranks),
                "hits_at_10": sum(rank <= 10 for rank in visible_ranks),
                "mean_reciprocal_rank": sum(1 / rank for rank in visible_ranks) / len(ranks),
            }
        totals[index_name] = counts
    return totals


def main() -> None:
    check_scoring()
    expanded = json.loads(EXPANSION.read_text(encoding="utf-8"))
    fixture = json.loads(TRIPLETS.read_text(encoding="utf-8"))
    if fingerprint(EXPANSION) != fixture["inputs"][EXPANSION.name]:
        raise ValueError("Triplet fixture and expanded draw are inconsistent")
    for package, expected in fixture["method"]["dependencies"].items():
        if importlib.metadata.version(package) != expected:
            raise ValueError(f"Pinned dependency version changed: {package}")

    items = fixture["items"]
    if len(items) != fixture["selection"]["selected_triplets"] or not items:
        raise ValueError("Unexpected number of triplets")
    targets = {
        item["page_id"]: (item["revision_id"], item["body_sha256"])
        for item in items
    }
    if len(targets) != len(items):
        raise ValueError("Target pages are duplicated in the triplet fixture")
    indexes, changed_tokens = build_indexes(expanded["summary"]["with_extracted_prose"], targets)
    results = evaluate(items, indexes)
    summary = summarize(results, indexes)

    raw = indexes["raw_bm25"]
    report = {
        "purpose": "Local BM25 smoke test for four controlled Finnish Wikipedia query triplets",
        "snapshot": fixture["snapshot"],
        "input_sha256": {path.name: fingerprint(path) for path in (EXPANSION, TRIPLETS, CORPUS)},
        "corpus": {
            "source_articles": expanded["summary"]["articles"],
            "nonempty_indexed_article_bodies": len(raw.lengths),
            "targets_verified_by_revision_and_body_sha256": len(targets),
            "indexed_token_instances": sum(raw.lengths.values()),
            "token_instances_changed_by_lemmatization": changed_tokens,
            "mean_document_tokens": raw.average_length,
        },
        "method": {
            "index_fields": "Article prose only. Titles are query labels and provenance.",
            "bm25": {
                "k1": K1,
                "b": B,
                "idf": "ln(1 + (N - df + 0.5) / (df + 0.5))",
                "parameters_reference": "https://lucene.apache.org/core/9_12_1/core/org/apache/lucene/search/similarities/BM25Similarity.html",
                "score": "idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * doc_len / mean_doc_len))",
            },
            "raw_tokens": "Use the recorded prose token rules and NFC casefolded surface tokens.",
            "lemmatized_tokens": "Apply the same algorithm to each query and document token. Replace an alphabetic token only if all retained recognized analyses provide one and the same single alphabetic lemma. Retain the casefolded surface token otherwise.",
            "ignored_analyses": "Guesses, nonfinite weights, derivational and stylistically marked readings.",
            "rank_policy": "Assign ranks only to documents with positive scores. Record both ends of a tie and use its worst rank when computing hit counts and reciprocal rank. A target without positive score contributes zero.",
            "dependencies": fixture["method"]["dependencies"],
            "limits": "The four targets are selected for clean edited forms absent from their raw prose. Zero raw scores for the edited forms follow from that design. This run checks the local pipeline and does not estimate general retrieval performance.",
        },
        "summary": summary,
        "results": results,
    }
    with Path(argv[1]).open("x", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")

    print(json.dumps(report["corpus"]))
    print(json.dumps(summary))
    for item in results:
        print(json.dumps({
            "title": item["title"],
            "query_ranks": {
                condition: {
                    model: {"rank": item["queries"][condition][model]["target_rank_worst"],
                            "token": item["queries"][condition][model]["query_token"],
                            "df": item["queries"][condition][model]["matching_documents"]}
                    for model in indexes
                }
                for condition in CONDITIONS
            },
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
