"""Freeze and score Estonian wording comparisons on two pinned collections."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path

from build_inputs import Snapshot, XML_SHA1, write_json
from build_pairs import extend_corpus
from extract_pilot_prose import folded, tokens
from prepare_candidates import INDEX_SHA256, SNAPSHOT, verify_file
from run_bm25_smoke_test import B, K1, BM25Index
from score import read_corpus
from score_retrieval import CUTOFF, reciprocal

PILOT = "pilot"
EXTENSION = "extension"
CONDITIONS = ("reference", "english", "russian")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def query_terms(case: dict) -> dict[str, tuple[str, list[str]]]:
    forms = case["forms"]
    if not (set(forms) <= set(CONDITIONS) and "reference" in forms and len(forms) >= 2):
        raise ValueError(f"Invalid wording conditions for {case['title']}")
    queries = {}
    for condition, form in forms.items():
        text = case["frame"].format(term=form["word"])
        queries[condition] = (text, [folded(token) for token in tokens(text)])
    rows = [terms for _, terms in queries.values()]
    if len(set(map(len, rows))) != 1 or len(set(map(tuple, rows))) != len(forms):
        raise ValueError(f"Expected distinct queries of equal length for {case['title']}")
    if sum(len(set(slot)) > 1 for slot in zip(*rows, strict=True)) != 1:
        raise ValueError(f"Expected one changed token for {case['title']}")
    return queries


def freeze(selection: Path, source: Path, output: Path) -> None:
    cases = read_json(selection)
    titles = {case["title"] for cohort in (PILOT, EXTENSION) for case in cases[cohort]}
    if len(titles) != len(cases[PILOT]) + len(cases[EXTENSION]):
        raise ValueError("Expected a distinct target for each comparison")
    for cohort, count in ((PILOT, 3), (EXTENSION, 2)):
        for case in cases[cohort]:
            if len(query_terms(case)) != count:
                raise ValueError(f"Unexpected number of query variants for {case['title']}")

    prior_fixture = source / "fixture.json"
    prior_corpus = source / "corpus.jsonl"
    base_ids = {row["page_id"] for row in read_json(prior_fixture)["documents"]}
    index, dump = source / "etwiki-index.txt.bz2", source / "etwiki.xml.bz2"
    verify_file(index, INDEX_SHA256)
    with dump.open("rb") as archive:
        if file_digest(archive, "sha1").hexdigest() != XML_SHA1:
            raise ValueError("Wikipedia XML does not match the pinned snapshot")
        snapshot = Snapshot(archive, index, dump.stat().st_size)
        articles = {}
        for title in sorted(titles):
            page_id = snapshot.ids_by_title.get(title)
            if page_id is None:
                raise ValueError(f"Target is absent from the pinned snapshot: {title}")
            article, reason = snapshot.get_article(page_id)
            if article is None:
                raise ValueError(f"Target {title} has no usable lead: {reason}")
            articles[title] = article

        comparison_leads = {}
        used = base_ids | {article["page_id"] for article in articles.values()}
        for case in cases[EXTENSION]:
            selected = 0
            for page_id in articles[case["title"]]["links"]:
                if page_id in used:
                    continue
                article, _ = snapshot.get_article(page_id)
                if article is None:
                    continue
                comparison_leads[page_id] = (case["title"], article)
                used.add(page_id)
                selected += 1
                if selected == 2:
                    break

    fixture = {
        "snapshot": {"date": SNAPSHOT, "index_sha256": INDEX_SHA256, "xml_sha1": XML_SHA1},
        "method": {"name": "exact_word_bm25", "k1": K1, "b": B, "top_k": CUTOFF},
        "cohorts": {},
    }
    output.mkdir()
    for cohort in (PILOT, EXTENSION):
        extra = comparison_leads if cohort == EXTENSION else {}
        targets = [articles[case["title"]] for case in cases[cohort]]
        documents, corpus = extend_corpus(prior_fixture, prior_corpus, targets + [row[1] for row in extra.values()])
        added = []
        for row in documents:
            page_id = row["page_id"]
            if page_id in base_ids:
                continue
            if page_id in extra:
                row.update(source="linked_lead", linked_from=extra[page_id][0])
            else:
                row["source"] = "exp09_target"
            added.append(row)
        fixture["cohorts"][cohort] = {
            "indexed_leads": len(documents),
            "added_documents": added,
            "targets": [
                {**case, "page_id": article["page_id"], "revision_id": article["revision_id"]}
                for case, article in zip(cases[cohort], targets, strict=True)
            ],
        }
        with (output / f"{cohort}-corpus.jsonl").open("x", encoding="utf-8") as stream:
            for article in corpus:
                stream.write(json.dumps(article, ensure_ascii=False) + "\n")
    write_json(output / "fixture.json", fixture)


def rank(index: BM25Index, terms: list[str], target: int) -> dict:
    scores = defaultdict(float)
    matches = {}
    for term in sorted(set(terms)):
        postings = index.postings.get(term, {})
        matches[term] = {"lead_count": len(postings), "target_occurrences": postings.get(target, 0)}
        for page_id, points in index.term_scores(term).items():
            scores[page_id] += points
    score = scores.get(target, 0.0)
    first = 1 + sum(points > score for points in scores.values()) if score else None
    last = sum(points >= score for points in scores.values()) if score else None
    return {
        "terms": matches,
        "matching_leads": len(scores),
        "target_rank_first": first,
        "target_rank_last": last,
        "reciprocal_rank_at_10": float(reciprocal(last)),
    }


def score(source: Path, output: Path) -> None:
    fixture = read_json(output / "fixture.json")
    prior = read_json(source / "fixture.json")["documents"]
    result = {}
    for cohort, group in fixture["cohorts"].items():
        index = BM25Index()
        documents = prior + group["added_documents"]
        for page_id, words in read_corpus(output / f"{cohort}-corpus.jsonl", documents).items():
            index.add(page_id, words)
        index.finalize()
        rows = []
        for case in group["targets"]:
            page_id = case["page_id"]
            for condition, (query, terms) in query_terms(case).items():
                rows.append({"title": case["title"], "page_id": page_id, "condition": condition,
                             "query": query, **rank(index, terms, page_id)})
        result[cohort] = {"indexed_leads": len(index.lengths), "intents": len(group["targets"]), "rows": rows}
    write_json(output / "results.json", result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freeze").add_argument("selection", type=Path)
    commands.add_parser("score")
    for command in commands.choices.values():
        command.add_argument("source", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "freeze":
        freeze(args.selection, args.source, args.output)
    else:
        score(args.source, args.output)


if __name__ == "__main__":
    main()
