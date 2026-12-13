"""Replay a Russian wrong-layout query against three fixed BM25 policies."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random

from extract_pilot_prose import TOKEN_PATTERN, folded, normalize
from run_bm25_smoke_test import B, K1, BM25Index, check_scoring

TOP_K = 3
LAYOUT_GROUPS = {"mixed_layout", "cyrillic_layout"}
CONTROL_GROUPS = {"clean_control", "unsupported_control"}

# These letters share physical keys on US QWERTY and the Russian layout.
# Restrict the pilot to tokens that need no punctuation keys.
LATIN_KEYS = "qwertyuiopasdfghjklzxcvbnm"
CYRILLIC_KEYS = "йцукенгшщзфывапролдячсмить"
TO_RUSSIAN = str.maketrans(LATIN_KEYS, CYRILLIC_KEYS)
TO_QWERTY = str.maketrans(CYRILLIC_KEYS, LATIN_KEYS)


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def keyed(rows: list[dict], key: str) -> dict:
    records = {row[key]: row for row in rows}
    if not records or len(records) != len(rows):
        raise ValueError(f"Expected unique, nonempty records keyed by {key}")
    return records


def lexical_tokens(text: str) -> list[str]:
    return [folded(word) for word in TOKEN_PATTERN.findall(normalize(text))]


def corrupt_query(query: str, original: str) -> tuple[str, dict]:
    """Generate the mistyped input from one frozen, authored token."""
    folded_original = folded(original)
    if not folded_original or any(letter not in CYRILLIC_KEYS for letter in folded_original):
        raise ValueError(f"Corruption needs Russian letter keys only: {original!r}")
    normalized_query = normalize(query)
    if TOKEN_PATTERN.findall(normalized_query).count(original) != 1:
        raise ValueError(f"Corruption token must appear once in {query!r}: {original!r}")
    typed = folded_original.translate(TO_QWERTY)
    damaged = TOKEN_PATTERN.sub(
        lambda match: typed if match.group() == original else match.group(),
        normalized_query,
    )
    return damaged, {"original": folded_original, "typed": typed}


def rank(index: BM25Index, doc_ids: list[str], terms: list[str], rewrite: dict | None = None) -> dict:
    scores = defaultdict(float)
    matched = defaultdict(list)
    for term in dict.fromkeys(terms):
        for page_id, score in index.term_scores(term).items():
            scores[page_id] += score
            matched[page_id].append(term)
    top = sorted(scores, key=lambda i: (-scores[i], doc_ids[i]))[:TOP_K]
    return {
        "tokens": terms,
        "match_count": len(scores),
        "rewritten_token": rewrite,
        "top_3": [
            {"doc_id": doc_ids[i], "score": scores[i], "matched_terms": matched[i]}
            for i in top
        ],
    }


def term_evidence(index: BM25Index, terms: list[str], protected: set[str]) -> tuple[list[dict], list[dict]]:
    evidence, candidates = [], []
    for term in dict.fromkeys(terms):
        document_frequency = len(index.postings.get(term, {}))
        # A repair is plausible only when it bridges a literal vocabulary gap.
        repair = None
        replacement_frequency = 0
        if term not in protected and document_frequency == 0 and term.isascii() and term.isalpha():
            repair = term.translate(TO_RUSSIAN)
            replacement_frequency = len(index.postings.get(repair, {}))
        evidence.append({
            "term": term,
            "document_frequency": document_frequency,
            "protected": term in protected,
            "mapped_form": repair,
            "mapped_document_frequency": replacement_frequency,
        })
        if replacement_frequency:
            candidates.append({
                "original": term,
                "repair": repair,
                "replacement_document_frequency": replacement_frequency,
            })
    return evidence, candidates


def compare_case(index: BM25Index, doc_ids: list[str], case: dict, protected: set[str]) -> dict:
    query = case["query"]
    group = case["group"]
    if group in LAYOUT_GROUPS:
        typed_query, corruption = corrupt_query(query, case["corrupt_token"])
    elif group in CONTROL_GROUPS and "corrupt_token" not in case:
        typed_query, corruption = query, None
    else:
        raise ValueError(f"Unknown group or invalid corruption field for {case['id']}")
    terms = lexical_tokens(typed_query)
    if not terms:
        raise ValueError(f"No searchable tokens in {case['id']}")
    literal = rank(index, doc_ids, terms)
    evidence, candidates = term_evidence(index, terms, protected)
    repaired = literal
    if len(candidates) == 1:
        repair = candidates[0]
        replaced = [repair["repair"] if term == repair["original"] else term for term in terms]
        repaired = rank(
            index, doc_ids, replaced, {"original": repair["original"], "repair": repair["repair"]}
        )
    arms = {
        "literal": literal,
        "repair_on_zero": repaired if literal["match_count"] == 0 else literal,
        "repair_on_missing_token": repaired,
    }
    if corruption:
        arms["clean_reference"] = rank(index, doc_ids, lexical_tokens(query))
    return {
        "case_id": case["id"],
        "group": group,
        "query": query,
        "search_query": typed_query,
        "tokens": terms,
        "corruption": corruption,
        "term_evidence": evidence,
        "candidates": candidates,
        "arms": arms,
    }


def build_review(cases: dict, rows: list[dict], documents: dict) -> tuple[list[dict], list[dict]]:
    pool, packet = [], []
    for row in rows:
        case_id = row["case_id"]
        case = cases[case_id]
        ids = set(case["source_hints"])
        ids.update(hit["doc_id"] for result in row["arms"].values() for hit in result["top_3"])
        missing = ids - documents.keys()
        if missing:
            raise ValueError(f"{case_id} has unknown source hints: {sorted(missing)}")
        shuffled = sorted(ids)
        random.Random(f"ru-calc-review-11:{case_id}").shuffle(shuffled)
        pool.append({"case_id": case_id, "doc_ids": shuffled})
        packet.append({
            "case_id": case_id,
            "query": case["query"],
            "intent": case["intent"],
            "articles": [
                {key: documents[doc_id][key] for key in ("id", "title", "text")} for doc_id in shuffled
            ],
        })
    return pool, packet


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--rankings", type=Path, required=True)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    paths = (args.rankings, args.pool, args.packet)
    if len({path.resolve() for path in paths}) != len(paths) or any(path.exists() for path in paths):
        parser.error("Rankings, pool and packet must be separate new files")

    check_scoring()
    documents = keyed(read(args.corpus), "id")
    fixture = read(args.queries)
    cases = keyed(fixture["cases"], "id")
    protected = {folded(term) for term in fixture["protected_tokens"]}
    if any(not term or lexical_tokens(term) != [term] for term in protected):
        raise ValueError("Protected terms must each be a complete lexical token")
    doc_ids = sorted(documents)
    index = BM25Index()
    for i, doc_id in enumerate(doc_ids):
        document = documents[doc_id]
        index.add(i, lexical_tokens(f"{document['title']}\n\n{document['text']}"))
    index.finalize()

    rows = [compare_case(index, doc_ids, case, protected) for case in cases.values()]
    pool, packet = build_review(cases, rows, documents)
    write(args.rankings, {
        "input_sha256": {
            "corpus": hashlib.sha256(args.corpus.read_bytes()).hexdigest(),
            "queries": hashlib.sha256(args.queries.read_bytes()).hexdigest(),
        },
        "documents": len(doc_ids),
        "bm25": {"k1": K1, "b": B, "top_k": TOP_K},
        "protected_tokens": sorted(protected),
        "rows": rows,
    })
    write(args.pool, pool)
    write(args.packet, packet)


if __name__ == "__main__":
    main()
