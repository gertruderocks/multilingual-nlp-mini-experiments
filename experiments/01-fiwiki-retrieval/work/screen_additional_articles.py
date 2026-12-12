from __future__ import annotations

import bz2
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from sys import argv

from extract_pilot_prose import extract_record, verify_markup_rules
from sample_pilot import (
    DOWNLOADS, DUMP_NAME, INDEX_NAME, PILOT_SEED, PROJECT, SOURCE,
    page_rank, read_dump_member, verify_snapshot,
)
from screen_pilot import screen

ADDITIONAL_ARTICLES = 500
MANIFEST_PATH = PROJECT / "fiwiki-20261201-pilot-manifest.json"
PILOT_SCREEN_PATH = PROJECT / "fiwiki-20261201-pilot-screening.json"


def fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def preflight(pilot: dict, methods: dict) -> None:
    if pilot["sampling"]["seed"] != PILOT_SEED or len(pilot["articles"]) != 40:
        raise ValueError("Unexpected original pilot or sampling seed")
    for package, expected in methods["dependencies"].items():
        if version(package) != expected:
            raise ValueError(f"Unexpected installed version for {package}")
    for wheel_name, expected in methods["wheel_sha256"].items():
        files = [path for directory in ("parser-wheel", "morphology-wheels")
                 if (path := DOWNLOADS / directory / wheel_name).is_file()]
        if len(files) != 1 or fingerprint(files[0]) != expected:
            raise ValueError(f"Could not verify dependency wheel {wheel_name}")
    verify_snapshot()
    verify_markup_rules()


def read_ranked_index() -> tuple[list[tuple[int, int]], dict[int, int]]:
    with bz2.open(SOURCE / INDEX_NAME, "rb") as index:
        records = []
        for line in index:
            offset, page_id, _title = line.split(b":", 2)
            records.append((int(offset), int(page_id)))
    offsets = sorted({offset for offset, _ in records})
    stops = offsets[1:] + [(SOURCE / DUMP_NAME).stat().st_size]
    boundaries = dict(zip(offsets, stops, strict=True))
    records.sort(key=page_rank)
    return records, boundaries


def strict_single_token_candidate(article: dict) -> bool:
    return (
        len(article["missing_title_tokens"]) == 1
        and article["has_unambiguous_inflection_outside_qualifier"]
    )


def analyze_cohort(pilot: dict) -> tuple[list[dict], dict]:
    records, boundaries = read_ranked_index()
    if len(records) != pilot["sampling"]["index_rows"]:
        raise ValueError("The index row count differs from the original pilot")
    original = [(a["page_id"], a["revision_id"], a["title"]) for a in pilot["articles"]]
    replayed = []
    pilot_exclusions = Counter()
    new_exclusions = Counter()
    expansion = []
    first_new_rank = None
    pilot_end_rank = None
    with (SOURCE / DUMP_NAME).open("rb") as archive:
        for rank, (offset, page_id) in enumerate(records, 1):
            page = read_dump_member(archive, offset, boundaries[offset])[page_id]
            revision = page.find("revision")
            wikitext = "" if revision is None else revision.findtext("text") or ""
            exclusions = pilot_exclusions if len(replayed) < len(original) else new_exclusions
            if page.findtext("ns") != "0":
                exclusions["outside_main_namespace"] += 1
                continue
            if page.find("redirect") is not None:
                exclusions["redirect"] += 1
                continue
            if revision is None or not wikitext.strip():
                exclusions["missing_or_empty_revision_text"] += 1
                continue

            title = page.findtext("title")
            revision_id = int(revision.findtext("id", ""))
            if len(replayed) < len(original):
                replayed.append((page_id, revision_id, title))
                if len(replayed) == len(original):
                    expected_rank = pilot["sampling"]["candidates_examined"]
                    if (replayed != original or rank != expected_rank
                            or dict(pilot_exclusions) != pilot["sampling"]["excluded"]):
                        raise ValueError("The original pilot could not be replayed exactly")
                    pilot_end_rank = rank
                    print(f"Replayed all {len(original)} pilot pages at the original index cutoff.", flush=True)
                continue

            if first_new_rank is None:
                first_new_rank = rank
            if not title or not revision.findtext("timestamp"):
                raise ValueError(f"Candidate {page_id} is missing revision provenance")
            article = extract_record({
                "page_id": page_id,
                "title": title,
                "revision_id": revision_id,
                "revision_timestamp_utc": revision.findtext("timestamp"),
                "revision_url": f"https://fi.wikipedia.org/w/index.php?oldid={revision_id}",
                "multistream_offset_bytes": offset,
                "seeded_index_rank": rank,
                "eligible_draw_position": len(original) + len(expansion) + 1,
                "wikitext": wikitext,
            })
            screened = screen(article)
            screened["exactly_one_missing_token_with_unambiguous_inflection"] = strict_single_token_candidate(screened)
            expansion.append(screened)
            if len(expansion) % 100 == 0:
                print(f"Screened {len(expansion)} of {ADDITIONAL_ARTICLES} additional articles.", flush=True)
            if len(expansion) == ADDITIONAL_ARTICLES:
                break

    if len(expansion) != ADDITIONAL_ARTICLES or pilot_end_rank is None or first_new_rank is None:
        raise ValueError("The fixed expansion could not be completed")
    original_ids = {page_id for page_id, _, _ in original}
    new_ids = {article["page_id"] for article in expansion}
    if original_ids & new_ids or len(new_ids) != ADDITIONAL_ARTICLES:
        raise ValueError("The expansion overlaps the original pilot or contains duplicate pages")
    if len({article["revision_id"] for article in expansion}) != ADDITIONAL_ARTICLES:
        raise ValueError("Duplicate revisions in the expansion")
    if rank - pilot_end_rank != len(expansion) + sum(new_exclusions.values()):
        raise ValueError("The expansion denominator does not reconcile")

    return expansion, {
        "seed": PILOT_SEED,
        "method": (
            "Replay the original 40 articles by ascending SHA-256 digest of '20261201:<page_id>', "
            "breaking ties by numeric page ID. Resume immediately after the original pilot. "
            "Take the next 500 pages with namespace ID 0, no redirect and nonempty revision text."
        ),
        "index_rows": len(records),
        "original_pilot_sampling": pilot["sampling"],
        "original_pilot_replayed": len(original),
        "additional_articles": ADDITIONAL_ARTICLES,
        "additional_eligible_positions": [len(original) + 1, len(original) + ADDITIONAL_ARTICLES],
        "first_accepted_index_rank": first_new_rank,
        "last_accepted_index_rank": rank,
        "additional_index_rows_examined": rank - pilot_end_rank,
        "additional_rows_excluded": dict(sorted(new_exclusions.items())),
    }


def summarize(articles: list[dict]) -> tuple[dict, list[dict]]:
    candidates = []
    for article in articles:
        matches = [
            {"title_form": word["title_form"], **match}
            for word in article["missing_word_evidence"] if not word["in_trailing_qualifier_only"]
            for match in word["analyzer_matches"] if not match["ambiguous_lexeme"]
        ]
        if bool(matches) != article["has_unambiguous_inflection_outside_qualifier"]:
            raise ValueError("Inconsistent analyzer screening result")
        if matches:
            candidates.append({
                "page_id": article["page_id"],
                "title": article["title"],
                "revision_url": article["revision_url"],
                "missing_title_tokens": article["missing_title_tokens"],
                "exactly_one_missing_title_token": article["exactly_one_missing_token_with_unambiguous_inflection"],
                "matches": matches,
            })

    body_count = sum(bool(article["prose_token_count"]) for article in articles)
    exact = sum(article["all_title_tokens_present"] for article in articles)
    phrase = sum(article["title_phrase_present"] for article in articles)
    if not (0 <= phrase <= exact <= body_count <= len(articles)):
        raise ValueError("Inconsistent prose and exact-overlap counts")
    if any(article["all_title_tokens_present"] for article in articles
           if article["has_unambiguous_inflection_outside_qualifier"]):
        raise ValueError("An exact-match article cannot have a missing-token candidate")
    if any(article["prose_token_count"] == 0 for article in articles
           if article["has_unambiguous_inflection_outside_qualifier"]):
        raise ValueError("An empty article cannot have a morphology candidate")

    summary = {
        "articles": len(articles),
        "with_extracted_prose": body_count,
        "empty_after_prose_extraction": len(articles) - body_count,
        "all_title_tokens_present": exact,
        "with_prose_and_missing_full_title_tokens": body_count - exact,
        "missing_only_trailing_qualifier_tokens": sum(
            article["all_tokens_present_excluding_trailing_qualifier"] and bool(article["missing_title_tokens"])
            for article in articles
        ),
        "title_phrase_present": phrase,
        "all_title_tokens_present_excluding_trailing_qualifier": sum(
            article["all_tokens_present_excluding_trailing_qualifier"] for article in articles
        ),
        "unambiguous_inflection_candidate_articles_outside_qualifier": len(candidates),
        "ambiguous_inflection_candidate_articles_outside_qualifier": sum(
            article["has_ambiguous_inflection_outside_qualifier"] for article in articles
        ),
        "articles_with_any_inflection_candidate_in_full_title": sum(
            any(word["analyzer_matches"] for word in article["missing_word_evidence"])
            for article in articles
        ),
        "unambiguous_candidates_with_exactly_one_missing_title_token": sum(
            candidate["exactly_one_missing_title_token"] for candidate in candidates
        ),
        "distinct_lemmas_with_unambiguous_inflection_candidates": len({
            match["title_analysis"]["lemma"]
            for candidate in candidates for match in candidate["matches"]
        }),
    }
    return summary, candidates


def main() -> None:
    pilot = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    pilot_screen = json.loads(PILOT_SCREEN_PATH.read_text(encoding="utf-8"))
    methods = pilot_screen["methods"]
    preflight(pilot, methods)
    articles, sampling = analyze_cohort(pilot)
    summary, candidates = summarize(articles)
    report = {
        "purpose": "Expanded eligibility screen for the Finnish Wikipedia self-retrieval pilot",
        "scope": (
            "Screen the next 500 eligible pages in the original seeded order. "
            "The original 40 pages are replayed for verification and excluded from the expansion counts. "
            "The candidate counts measure eligibility under the pilot rules. "
            "The retrieval and matched-control checks are separate stages."
        ),
        "snapshot": pilot["snapshot"],
        "inputs": {
            path.name: fingerprint(path) for path in (MANIFEST_PATH, PILOT_SCREEN_PATH)
        },
        "sampling": sampling,
        "methods": methods,
        "summary": summary,
        "findings": {
            "recognized_inflection_outside_title_qualifier": len(candidates),
            "clean_single_token_candidates": summary["unambiguous_candidates_with_exactly_one_missing_title_token"],
            "interpretation": (
                "Use these counts to assess how often the screening rules identify candidates "
                "in this fixed draw. Retrieval scores and matched-control results remain separate."
            ),
        },
        "unambiguous_candidates": candidates,
        "articles": articles,
    }
    with Path(argv[1]).open("x", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(summary))
    print(json.dumps({
        "index_rows_examined": sampling["additional_index_rows_examined"],
        "index_rows_excluded": sampling["additional_rows_excluded"],
        "example_titles": [candidate["title"] for candidate in candidates[:5]],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
