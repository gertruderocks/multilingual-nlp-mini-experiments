"""Compare query expansion against experiment 01's fixed lemmatized index."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from collections.abc import Iterator
from fractions import Fraction
from hashlib import sha256 as digest
from importlib.metadata import version
import json
from pathlib import Path

from build_independent_triplets import REFERENCE_COMMIT, REFERENCE_HASHES
from build_retrieval_corpus import BACKGROUND, FIXTURE, SMOKE_REPORT, sha256
from extract_pilot_prose import folded, tokens
from make_query_triplets import EXPANSION, recognized_analyses
from query_edits import display_case
from run_bm25_smoke_test import B, K1, check_scoring, lemmatized_term
from sample_pilot import DOWNLOADS, verify_snapshot
from score_retrieval import (
    CUTOFF, MANIFEST, build_shared_indexes, corpus_documents, query_normalization,
    read_json, reciprocal,
)

SAVED_RESULTS = MANIFEST.with_name("fiwiki-20261201-retrieval-results.json")
AMBIGUOUS = {"ambiguous_lemma", "multiple_lemmas_in_reading"}
FRESH_SEED = "fiwiki-exp02"
FRESH_LIMIT = 12


def write_json(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def check_inputs() -> tuple[dict, dict, dict]:
    manifest = read_json(MANIFEST)
    previous = read_json(SAVED_RESULTS)
    expected = previous["input_sha256"]
    actual = {path.name: sha256(path) for path in (FIXTURE, BACKGROUND, SMOKE_REPORT, MANIFEST)}
    if actual != expected or manifest["protocol"]["bm25"] != {"k1": K1, "b": B}:
        raise ValueError("Experiment 01's corpus, query inputs, or BM25 settings changed")
    fixture = read_json(FIXTURE)
    for name, pinned in {**fixture["method"]["dependencies"], "pyomorfi": "1.0.1"}.items():
        if version(name) != pinned:
            raise ValueError(f"Pinned dependency version changed for {name}")
    verify_snapshot()
    return manifest, fixture, previous


def corpus_metadata(manifest: dict) -> dict[int, dict]:
    expanded = read_json(EXPANSION)
    if sha256(EXPANSION) != read_json(FIXTURE)["inputs"][EXPANSION.name]:
        raise ValueError("The background article metadata changed")
    rows = expanded["articles"] + manifest["target_pages"] + manifest["linked_competitor_pages"]
    metadata = {row["page_id"]: row for row in rows}
    return {page_id: metadata[page_id] for page_id in manifest["corpus_page_ids"]}


def reference_nouns(lemmas: set[str]) -> Iterator[tuple[str, str, dict]]:
    for filename, expected in REFERENCE_HASHES.items():
        path = DOWNLOADS / "reference-ftb" / filename
        if sha256(path) != expected:
            raise ValueError(f"Reference checksum mismatch for {filename}")
        with path.open(encoding="utf-8") as stream:
            sentence = ""
            for line in stream:
                if line.startswith("# sent_id = "):
                    sentence = line.removeprefix("# sent_id = ").strip()
                if line.startswith("#") or not line.strip():
                    continue
                token_id, form, lemma, upos, _, features, *_ = line.rstrip("\n").split("\t")
                word, base = folded(form), folded(lemma)
                if (
                    not token_id.isdigit() or upos != "NOUN" or base not in lemmas
                    or not word.isalpha() or "Number=Sing" not in features.split("|")
                ):
                    continue
                features_by_name = dict(feature.split("=", 1) for feature in features.split("|"))
                case = features_by_name.get("Case")
                if case:
                    yield base, word, {
                        "file": filename, "sentence_id": sentence, "token_id": int(token_id),
                        "form": form, "lemma": lemma, "case": case,
                    }


def fresh_queries(manifest: dict, fixture: dict) -> dict:
    metadata = corpus_metadata(manifest)
    old_ids = {row["page_id"] for row in fixture["items"]}
    old_terms = {folded(q["word"]) for row in fixture["items"] for q in row["queries"].values()}
    titles = {folded(metadata[pid]["title"]) for pid in metadata.keys() - old_ids
              if metadata[pid]["title"].isalpha()}
    nominatives = {}
    inflections = defaultdict(dict)
    for lemma, form, evidence in reference_nouns(titles):
        if lemma == form and evidence["case"] == "Nom":
            nominatives.setdefault(lemma, evidence)
        if lemma != form and evidence["case"] != "Nom" and form not in old_terms:
            inflections[lemma].setdefault(form, evidence)

    def selection_key(item: dict) -> bytes:
        return digest(f"{FRESH_SEED}:{item['page_id']}:{folded(item['word'])}".encode()).digest()

    eligible = []
    for page_id, prose in corpus_documents(manifest):
        title = metadata[page_id]["title"]
        lemma = folded(title)
        if page_id in old_ids or not title.isalpha() or lemma not in nominatives:
            continue
        body_terms = {folded(word) for word in tokens(prose)}
        if lemma not in body_terms:
            continue
        for form, evidence in inflections[lemma].items():
            if form in body_terms:
                continue
            word = display_case(form, title)
            status = query_normalization(word)
            if status in AMBIGUOUS:
                eligible.append({
                    "page_id": page_id, "title": title, "revision_id": metadata[page_id]["revision_id"],
                    "word": word, "normalization_status": status,
                    "nominative_evidence": nominatives[lemma], "query_evidence": evidence,
                })

    items = []
    seen_ids, seen_terms = set(), set()
    for item in sorted(eligible, key=selection_key):
        page_id, form = item["page_id"], folded(item["word"])
        if page_id not in seen_ids and form not in seen_terms and len(items) < FRESH_LIMIT:
            items.append(item)
            seen_ids.add(page_id)
            seen_terms.add(form)
    return {
        "reference_commit": REFERENCE_COMMIT,
        "reference_sha256": REFERENCE_HASHES,
        "seed": FRESH_SEED,
        "limit": FRESH_LIMIT,
        "eligible_title_form_pairs": len(eligible),
        "eligible_titles": len({item["page_id"] for item in eligible}),
        "items": items,
    }


def expansion_terms(word: str) -> tuple[str, ...]:
    surface = folded(word)
    if not surface.isalpha():
        return (surface,)
    lemmas = {
        folded(analysis.lemmas[0]) for analysis in recognized_analyses(word)
        if len(analysis.lemmas) == 1 and folded(analysis.lemmas[0]).isalpha()
        and not analysis.misc.get("Derivation") and not analysis.ufeats.get("Style")
    }
    return (surface, *sorted(lemmas - {surface}))


def rank(index, terms: tuple[str, ...], target: int, metadata: dict) -> dict:
    scores = {}
    matches = defaultdict(list)
    for term in terms:
        for page_id, score in index.term_scores(term).items():
            scores[page_id] = max(scores.get(page_id, 0.0), score)
            matches[page_id].append(term)
    ordered = sorted(scores, key=lambda page_id: (-scores[page_id], page_id))
    score = scores.get(target)
    return {
        "query_terms": list(terms),
        "matching_documents": len(scores),
        "target_score": score or 0.0,
        "target_rank_best": None if score is None else 1 + sum(value > score for value in scores.values()),
        "target_rank_worst": None if score is None else sum(value >= score for value in scores.values()),
        "top_10": [
            {
                "page_id": page_id, "title": metadata[page_id]["title"],
                "revision_id": metadata[page_id]["revision_id"],
                "score": scores[page_id], "matched_terms": matches[page_id],
            }
            for page_id in ordered[:CUTOFF]
        ],
    }


def query_pairs(previous: dict, fresh: dict) -> Iterator[tuple[str, int, str, dict | None]]:
    for row in previous["results"]:
        for condition, query in row["queries"].items():
            saved = query["lemmatized_bm25"]
            cohort = condition
            if condition == "finnish_inflection" and saved["target_rank_worst"] is None:
                if query["normalization_status"] not in AMBIGUOUS:
                    raise ValueError("An experiment 01 miss has an unexpected normalization status")
                cohort = "original_miss"
            yield cohort, row["page_id"], query["word"], saved
    for item in fresh["items"]:
        yield "fresh_ambiguous", item["page_id"], item["word"], None


def summarize(rows: list[dict]) -> dict:
    baseline = [row["baseline"]["target_rank_worst"] for row in rows]
    expanded = [row["expanded"]["target_rank_worst"] for row in rows]

    def aggregate(ranks):
        rr = list(map(reciprocal, ranks))
        return {
            "hits_at_10": sum(value > 0 for value in rr),
            "mrr_at_10": float(sum(rr, Fraction(0)) / len(rr)),
            "ranked": sum(rank is not None for rank in ranks),
        }

    return {
        "queries": len(rows), "baseline": aggregate(baseline), "expanded": aggregate(expanded),
        "added_hits_at_10": sum(not reciprocal(a) and bool(reciprocal(b))
                               for a, b in zip(baseline, expanded, strict=True)),
        "lost_hits_at_10": sum(bool(reciprocal(a)) and not reciprocal(b)
                              for a, b in zip(baseline, expanded, strict=True)),
    }


def compare(manifest: dict, previous: dict, fresh: dict) -> dict:
    check_scoring()
    indexes, changed_tokens = build_shared_indexes(manifest)
    index = indexes["lemmatized_bm25"]
    if changed_tokens != previous["corpus"]["token_instances_changed_by_lemmatization"]:
        raise ValueError("Index token normalization differed from experiment 01")
    if sum(index.lengths.values()) != previous["corpus"]["token_instances"]:
        raise ValueError("Index token count differed from experiment 01")

    metadata = corpus_metadata(manifest)
    cohorts = defaultdict(list)
    for cohort, page_id, word, saved in query_pairs(previous, fresh):
        baseline = rank(index, (lemmatized_term(word),), page_id, metadata)
        if saved is not None:
            for key in ("matching_documents", "target_score", "target_rank_best", "target_rank_worst"):
                if baseline[key] != saved[key]:
                    raise ValueError(f"Baseline replay differs for {word} ({page_id}): {key}")
            if baseline["query_terms"] != [saved["query_token"]]:
                raise ValueError(f"Baseline query token differs for {word} ({page_id})")
        expanded = rank(index, expansion_terms(word), page_id, metadata)
        old_ids = {row["page_id"] for row in baseline["top_10"]}
        new_ids = {row["page_id"] for row in expanded["top_10"]}
        cohorts[cohort].append({
            "word": word, "target_page_id": page_id, "target_title": metadata[page_id]["title"],
            "target_revision_id": metadata[page_id]["revision_id"],
            "normalization_status": query_normalization(word),
            "baseline": baseline, "expanded": expanded,
            "entered_top_10": sorted(new_ids - old_ids), "left_top_10": sorted(old_ids - new_ids),
        })
    counts = Counter({key: len(rows) for key, rows in cohorts.items()})
    if counts["original_miss"] != 8 or not counts["fresh_ambiguous"]:
        raise ValueError("Expected eight original misses and at least one fresh query")
    return {
        "source_results_sha256": sha256(SAVED_RESULTS),
        "bm25": {"k1": K1, "b": B},
        "corpus_pages": len(index.lengths), "top_k": CUTOFF,
        "summary": {key: summarize(rows) for key, rows in cohorts.items()},
        "cohorts": dict(cohorts),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, help="write fresh query fixture without scoring")
    parser.add_argument("--fresh", type=Path, help="read frozen fresh query fixture")
    parser.add_argument("--output", type=Path, help="write scored results")
    args = parser.parse_args()
    if not (args.freeze and not (args.fresh or args.output)
            or args.fresh and args.output and not args.freeze):
        parser.error("use --freeze PATH or --fresh PATH --output PATH")

    manifest, fixture, previous = check_inputs()
    if args.freeze:
        write_json(args.freeze, fresh_queries(manifest, fixture))
    else:
        report = compare(manifest, previous, read_json(args.fresh))
        report["fresh_queries_sha256"] = sha256(args.fresh)
        write_json(args.output, report)
        print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
