"""Compare exact-word retrieval with one Estonian query alias."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path

from extract_pilot_prose import folded, tokens
from run_bm25_smoke_test import B, K1, BM25Index

SPELLING = "vebinar"
ALIAS = "veebiseminar"
TOP_K = 3
METHOD = {"token": SPELLING, "alias": ALIAS, "k1": K1, "b": B, "top_k": TOP_K}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def words(text: str) -> list[str]:
    return [folded(token) for token in tokens(text)]


def build_index(bodies: dict[int, list[str]]) -> BM25Index:
    index = BM25Index()
    for page_id, body in bodies.items():
        index.add(page_id, body)
    index.finalize()
    return index


def retrieve(index: BM25Index, titles: dict[int, str], query: str, target: int, candidate: bool) -> dict:
    terms = set(words(query))
    apply_alias = candidate and SPELLING in terms and ALIAS not in terms
    scores = defaultdict(float)
    for term in sorted(terms):
        contribution = index.term_scores(term)
        if term == SPELLING and apply_alias:
            for page_id, score in index.term_scores(ALIAS).items():
                contribution[page_id] = max(score, contribution.get(page_id, 0.0))
        for page_id, score in contribution.items():
            scores[page_id] += score

    matches = sorted(scores, key=lambda page_id: (-scores[page_id], page_id))
    possible_terms = sorted(terms | ({ALIAS} if apply_alias else set()))
    return {
        "alias_applied": apply_alias,
        "target_rank": matches.index(target) + 1 if target in scores else None,
        "matching_pages": len(matches),
        "top_results": [
            {
                "page_id": page_id,
                "title": titles[page_id],
                "matched_terms": [term for term in possible_terms if page_id in index.postings.get(term, {})],
            }
            for page_id in matches[:TOP_K]
        ],
    }


def compare(index: BM25Index, titles: dict[int, str], query: str, target: int) -> dict:
    if target not in titles:
        raise ValueError(f"The intended page is missing from the index: {target}")
    return {
        "query": query,
        "target": target,
        "baseline": retrieve(index, titles, query, target, candidate=False),
        "candidate": retrieve(index, titles, query, target, candidate=True),
    }


def in_top_results(run: dict, target: int) -> bool:
    return any(row["page_id"] == target for row in run["top_results"])


def mock(fixture: Path) -> dict:
    data = load(fixture)
    titles = {doc["id"]: doc["title"] for doc in data["documents"]}
    if len(titles) != len(data["documents"]):
        raise ValueError("The mock collection contains duplicate document IDs")
    index = build_index({
        doc["id"]: words(f'{doc["title"]} {doc["body"]}') for doc in data["documents"]
    })
    rows = []
    for case in data["cases"]:
        relevant = set(case["relevant"])
        if case["target"] not in relevant or not relevant <= titles.keys():
            raise ValueError(f"Invalid relevance labels for {case['id']}")
        for query in case["queries"]:
            row = compare(index, titles, query["text"], case["target"])
            before = [hit["page_id"] for hit in row["baseline"]["top_results"]]
            after = [hit["page_id"] for hit in row["candidate"]["top_results"]]
            rows.append({
                "case": case["id"],
                "group": case["group"],
                "label": query["label"],
                **row,
                "new_off_intent": [page_id for page_id in after if page_id not in before and page_id not in relevant],
                "displaced_relevant": [page_id for page_id in before if page_id not in after and page_id in relevant],
            })

    adapted = [row for row in rows if row["group"] == "task" and row["label"] == "adapted"]
    canonical = [row for row in rows if row["group"] == "task" and row["label"] == "canonical"]
    out_of_scope = [row for row in rows if row["group"] == "unchanged_control"]
    literal_controls = [row for row in rows if row["group"] == "alias_control"]
    if not all((adapted, canonical, out_of_scope, literal_controls)):
        raise ValueError("The fixture needs adapted tasks, canonical tasks, out-of-scope checks, and literal controls")
    if any(not row["candidate"]["alias_applied"] for row in adapted + literal_controls):
        raise ValueError("Each adapted task and literal control must trigger the candidate alias")
    checks = {
        "adapted_targets_in_top_three": all(in_top_results(row["candidate"], row["target"]) for row in adapted),
        "previous_target_hits_preserved": all(
            in_top_results(row["candidate"], row["target"]) or not in_top_results(row["baseline"], row["target"])
            for row in rows
        ),
        "scope_checks_unchanged": all(row["baseline"] == row["candidate"] for row in canonical + out_of_scope),
        "literal_controls_have_no_new_off_intent_results": all(not row["new_off_intent"] for row in literal_controls),
    }
    return {"method": METHOD, "indexed_pages": len(titles), "checks": checks, "rows": rows}


def known(corpus: Path) -> dict:
    # The known miss uses the same extracted leads and hashes as experiment #9.
    from score import read_corpus

    experiments = Path(__file__).resolve().parents[1]
    base = load(experiments / "05-etwiki-retrieval" / "fixture.json")["documents"]
    extension = load(experiments / "09-etwiki-wording" / "fixture.json")["cohorts"]["extension"]
    documents = base + extension["added_documents"]
    titles = {document["page_id"]: document["title"] for document in documents}
    target = next(case["page_id"] for case in extension["targets"] if case["title"] == "Veebiseminar")
    index = build_index(read_corpus(corpus, documents))
    return {"method": METHOD, "indexed_pages": len(titles), **compare(index, titles, SPELLING, target)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("mock", "known"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = (mock if args.mode == "mock" else known)(args.input)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
