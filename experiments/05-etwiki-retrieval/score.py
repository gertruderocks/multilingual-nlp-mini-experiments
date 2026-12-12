"""Replay raw and lemmatized BM25 on the frozen Estonian article leads."""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from functools import cache
from hashlib import file_digest, sha256
from importlib.metadata import version
import json
from pathlib import Path

from estnltk.vabamorf.morf import Vabamorf
from extract_pilot_prose import folded, tokens
from query_edits import align, edit_positions
from run_bm25_smoke_test import B, K1, BM25Index, check_scoring
from score_retrieval import CUTOFF, reciprocal

CONDITIONS = ("exact_title", "estonian_inflection", "matched_nonword")
METHODS = ("raw_bm25", "lemmatized_bm25")
SPELLING_GROUPS = ("adds_s", "other_change")
ESTNLTK_VERSION = "1.7.5"
ANALYZER_OPTIONS = {
    "disambiguate": False, "guess": False, "propername": False, "compound": False,
}


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


@cache
def normalize_word(surface: str) -> dict:
    """Keep an alphabetic whole lemma only when the readings agree."""
    readings = []
    if surface.isalpha():
        readings = Vabamorf.instance().analyze([surface], **ANALYZER_OPTIONS)[0]["analysis"]
    lemmas = sorted({folded(reading["lemma"]) for reading in readings})
    term = surface
    if not surface.isalpha():
        status = "not_alphabetic"
    elif not readings:
        status = "no_analysis"
    elif len(lemmas) > 1:
        status = "ambiguous_lemma"
    elif not lemmas[0].isalpha():
        status = "non_alphabetic_lemma"
    else:
        term = lemmas[0]
        status = "retained_surface" if term == surface else "changed_to_lemma"
    return {
        "term": term,
        "status": status,
        "candidate_lemmas": lemmas,
        "readings": [
            {key: reading[key] for key in ("lemma", "root_tokens", "partofspeech", "form")}
            for reading in readings
        ],
    }


def read_corpus(path: Path, documents: list[dict]) -> dict[int, list[str]]:
    expected = {document["page_id"]: document for document in documents}
    if not expected or len(expected) != len(documents):
        raise ValueError("The corpus manifest must list distinct pages")
    bodies = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            article = json.loads(line)
            page_id = article["page_id"]
            document = expected.get(page_id)
            if document is None or page_id in bodies:
                raise ValueError(f"Unexpected or duplicate corpus page {page_id}")
            prose = article["prose"]
            if any(article[key] != document[key] for key in ("title", "revision_id")) or (
                sha256(prose.encode("utf-8")).hexdigest() != document["lead_sha256"]
            ):
                raise ValueError(f"Article lead or revision differs from the manifest for page {page_id}")
            words = [folded(word) for word in tokens(prose)]
            if not words:
                raise ValueError(f"Article lead contains no searchable words for page {page_id}")
            bodies[page_id] = words
    if bodies.keys() != expected.keys():
        raise ValueError("Extracted corpus pages differ from the document manifest")
    return bodies


def validate_targets(targets: list[dict], documents: dict[int, dict], bodies: dict[int, list[str]]) -> None:
    ids = [target["page_id"] for target in targets]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("The query fixture must list distinct target pages")
    inflections = set()
    for target in targets:
        page_id = target["page_id"]
        document = documents.get(page_id)
        if document is None or target["title"] != document["title"]:
            raise ValueError(f"Query target differs from the document manifest for page {page_id}")
        queries = target["queries"]
        if set(queries) != set(CONDITIONS) or queries["exact_title"] != target["title"]:
            raise ValueError(f"Incorrect query conditions or exact title for page {page_id}")
        exact, inflected, control = (folded(queries[name]) for name in CONDITIONS)
        if len({exact, inflected, control}) != 3 or not all(
            word.isalpha() for word in (exact, inflected, control)
        ):
            raise ValueError(f"Expected three distinct alphabetic queries for page {page_id}")
        lead = bodies[page_id]
        if exact != folded(target["lemma"]) or exact not in lead or inflected in lead or control in lead:
            raise ValueError(f"Target lead fails the exact token checks for page {page_id}")
        group = "adds_s" if inflected == exact + "s" else "other_change"
        if target["spelling_change"] != group or inflected in inflections:
            raise ValueError(f"Unexpected spelling group or repeated inflection for page {page_id}")
        if edit_positions(align(exact, inflected)) != edit_positions(align(exact, control)):
            raise ValueError(f"Control edit operations differ from the inflection for page {page_id}")
        inflections.add(inflected)


def build_indexes(bodies: dict[int, list[str]]) -> tuple[dict[str, BM25Index], Counter]:
    raw, lemmatized = BM25Index(), BM25Index()
    counts = Counter()
    for page_id, words in bodies.items():
        analyses = [normalize_word(word) for word in words]
        raw.add(page_id, words)
        lemmatized.add(page_id, [analysis["term"] for analysis in analyses])
        counts.update(analysis["status"] for analysis in analyses)
    raw.finalize()
    lemmatized.finalize()
    return {"raw_bm25": raw, "lemmatized_bm25": lemmatized}, counts


def evaluate(targets: list[dict], documents: dict[int, dict], indexes: dict[str, BM25Index]) -> list[dict]:
    results = []
    for target in targets:
        page_id = target["page_id"]
        queries = {}
        for condition in CONDITIONS:
            word = target["queries"][condition]
            surface = folded(word)
            normalization = normalize_word(surface)
            queries[condition] = {
                "word": word,
                "normalization": normalization,
                "raw_bm25": indexes["raw_bm25"].run(surface, page_id),
                "lemmatized_bm25": indexes["lemmatized_bm25"].run(normalization["term"], page_id),
            }
        results.append({
            **{key: target[key] for key in ("page_id", "title", "lemma", "spelling_change")},
            "revision_id": documents[page_id]["revision_id"],
            "queries": queries,
        })
    return results


def summarize(rows: list[dict]) -> dict:
    groups = {}
    for condition in CONDITIONS:
        queries = [row["queries"][condition] for row in rows]
        group = {"queries": len(queries)}
        for method in METHODS:
            ranks = [query[method]["target_rank_worst"] for query in queries]
            group[method] = {
                "hits_at_1": ranks.count(1),
                "hits_at_10": sum(rank is not None and rank <= CUTOFF for rank in ranks),
                "ranked": sum(rank is not None for rank in ranks),
                "mrr_at_10": float(sum(map(reciprocal, ranks), Fraction()) / len(ranks)),
            }
        group["query_normalization"] = dict(sorted(Counter(
            query["normalization"]["status"] for query in queries
        ).items()))
        groups[condition] = group
    return groups


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if version("estnltk") != ESTNLTK_VERSION:
        raise ValueError(f"Expected EstNLTK {ESTNLTK_VERSION}")
    if args.output.exists():
        parser.error("the output file already exists")
    check_scoring()

    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    bodies = read_corpus(args.corpus, fixture["documents"])
    documents = {document["page_id"]: document for document in fixture["documents"]}
    targets = fixture["targets"]
    validate_targets(targets, documents, bodies)
    indexes, counts = build_indexes(bodies)
    results = evaluate(targets, documents, indexes)
    by_spelling = {
        group: [row for row in results if row["spelling_change"] == group]
        for group in SPELLING_GROUPS
    }
    report = {
        "input_sha256": {"fixture": file_hash(args.fixture), "corpus": file_hash(args.corpus)},
        "analyzer": {"estnltk": ESTNLTK_VERSION, "options": ANALYZER_OPTIONS},
        "bm25": {"k1": K1, "b": B},
        "primary_metric": "MRR@10",
        "corpus": {
            "pages": len(bodies),
            "token_instances": counts.total(),
            "token_normalization": dict(sorted(counts.items())),
        },
        "summary": {
            "all_targets": summarize(results),
            "by_spelling_change": {
                group: summarize(rows) for group, rows in by_spelling.items() if rows
            },
        },
        "results": results,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
