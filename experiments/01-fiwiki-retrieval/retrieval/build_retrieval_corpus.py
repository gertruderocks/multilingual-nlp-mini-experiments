"""Freeze the shared retrieval corpus before running either BM25 variant."""
from __future__ import annotations

import bz2
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

import mwparserfromhell

from extract_pilot_prose import SKIP_TAGS, extract_prose, folded, keep_body, normalize, tokens
from sample_pilot import DUMP_NAME, INDEX_NAME, PROJECT, SOURCE, read_dump_member, verify_snapshot

FIXTURE = PROJECT / "fiwiki-20261201-independent-triplets.json"
BACKGROUND = PROJECT / "work" / "fiwiki-20261201-bm25-corpus.jsonl"
SMOKE_REPORT = PROJECT / "fiwiki-20261201-bm25-smoke-test.json"
CANDIDATE_LINKS = 24
COMPETITORS_PER_TARGET = 3
DISAMBIGUATION_TEMPLATES = {"täsmennys", "täsmennyssivu", "disambig"}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def title_key(text: str) -> str:
    stem = normalize(text).split("#", 1)[0].strip().lstrip(":")
    title = " ".join(stem.replace("_", " ").split())
    return title[:1].upper() + title[1:]


def article_links(wikitext: str) -> tuple[list[str], bool]:
    code = mwparserfromhell.parse(wikitext)
    disambiguation = any(
        folded(str(template.name).strip()) in DISAMBIGUATION_TEMPLATES
        for template in code.filter_templates(recursive=False)
    )
    body = keep_body(code)
    for node in reversed(body.filter_templates()):
        body.remove(node)
    for tag in reversed(body.filter_tags()):
        if str(tag.tag).strip().casefold() in SKIP_TAGS:
            body.remove(tag)
    titles = (title_key(str(link.title)) for link in body.filter_wikilinks())
    return list(dict.fromkeys(title for title in titles if title and ":" not in title)), disambiguation


def index_records(titles: set[str], collect_offsets: bool = False) -> tuple[dict, dict]:
    found = {}
    offsets = set()
    with bz2.open(SOURCE / INDEX_NAME, "rb") as stream:
        for line in stream:
            offset, page_id, raw_title = line.rstrip(b"\n").split(b":", 2)
            if collect_offsets:
                offsets.add(int(offset))
            title = raw_title.decode("utf-8")
            if title in titles:
                found[title] = (int(offset), int(page_id))
    starts = sorted(offsets)
    stops = starts[1:] + [(SOURCE / DUMP_NAME).stat().st_size] if starts else []
    return found, dict(zip(starts, stops, strict=True))


def read_page(archive, boundaries, reference):
    offset, page_id = reference
    return read_dump_member(archive, offset, boundaries[offset])[page_id]


def page_document(page, offset) -> dict | None:
    if page.findtext("ns") != "0" or page.find("redirect") is not None:
        return None
    wikitext = page.findtext("revision/text") or ""
    prose = "\n\n".join(extract_prose(wikitext))
    if not prose:
        return None
    revision_id = int(page.findtext("revision/id", ""))
    return {
        "page_id": int(page.findtext("id", "")),
        "title": page.findtext("title", ""),
        "revision_id": revision_id,
        "revision_url": f"https://fi.wikipedia.org/w/index.php?oldid={revision_id}",
        "multistream_offset_bytes": offset,
        "body_sha256": hashlib.sha256(prose.encode("utf-8")).hexdigest(),
        "body_token_count": len(tokens(prose)),
    }


def build_link_pool(archive, boundaries, records: dict) -> tuple[dict, dict]:
    links_by_source = {}
    redirect_targets = {}
    for title, reference in sorted(records.items()):
        page = read_page(archive, boundaries, reference)
        if page.findtext("ns") != "0":
            continue
        redirect = page.find("redirect")
        if redirect is None:
            links_by_source[title] = title
        elif dest := title_key(redirect.get("title", "")):
            if ":" not in dest:
                redirect_targets[title] = dest
    linked_records, _ = index_records(set(redirect_targets.values()) - records.keys())
    records = records | linked_records
    links_by_source.update(redirect_targets)

    available = {}
    for canonical_title in sorted(set(links_by_source.values()) & records.keys()):
        reference = records[canonical_title]
        page = read_page(archive, boundaries, reference)
        if document := page_document(page, reference[0]):
            links, _ = article_links(page.findtext("revision/text") or "")
            available[canonical_title] = (document, set(links))
    return links_by_source, available


def choose_competitors(available, links_by_source, targets):
    target_ids = {target["page_id"] for target, _ in targets}
    competitor_pages = {}
    assignments = []
    for target, target_links in targets:
        linked_titles = set(target_links)
        candidates = []
        seen = set()
        for position, source_title in enumerate(target_links[:CANDIDATE_LINKS], 1):
            canonical = links_by_source.get(source_title)
            if canonical not in available or canonical in seen:
                continue
            document, candidate_links = available[canonical]
            if document["page_id"] in target_ids:
                continue
            seen.add(canonical)
            overlap = len(linked_titles & candidate_links)
            union = len(linked_titles | candidate_links)
            incoming = title_key(target["title"]) in candidate_links
            if target["is_disambiguation"]:
                rank_key = (position, document["page_id"])
            else:
                rank_key = (not incoming, -Fraction(overlap, union or 1), position, document["page_id"])
            reason = {
                "page_id": document["page_id"],
                "title": canonical,
                "outgoing_link_title": source_title,
                "outgoing_link_position": position,
                "links_back_to_target": incoming,
                "shared_outgoing_links": overlap,
                "distinct_outgoing_links_in_union": union,
            }
            candidates.append((rank_key, reason, document))
        chosen = sorted(candidates, key=lambda candidate: candidate[0])[:COMPETITORS_PER_TARGET]
        for _, reason, document in chosen:
            competitor_pages[reason["page_id"]] = document
        assignments.append({
            "target_page_id": target["page_id"],
            "target_title": target["title"],
            "target_is_disambiguation": target["is_disambiguation"],
            "eligible_competitors": len(candidates),
            "linked_competitors": [reason for _, reason, _ in chosen],
        })
    return assignments, competitor_pages


def check_background() -> list[int]:
    smoke = json.loads(SMOKE_REPORT.read_text(encoding="utf-8"))
    if sha256(BACKGROUND) != smoke["input_sha256"][BACKGROUND.name]:
        raise ValueError("The smoke-test article bodies do not match the original corpus")
    with BACKGROUND.open(encoding="utf-8") as stream:
        pages = [json.loads(line)["page_id"] for line in stream]
    if len(set(pages)) != len(pages) or len(pages) != smoke["corpus"]["nonempty_indexed_article_bodies"]:
        raise ValueError("The smoke-test corpus contains an unexpected set of page IDs")
    return pages


def main():
    verify_snapshot()
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    background = check_background()
    _, boundaries = index_records(set(), collect_offsets=True)
    with (SOURCE / DUMP_NAME).open("rb") as archive:
        targets = []
        for row in fixture["items"]:
            offset, page_id = row["multistream_offset_bytes"], row["page_id"]
            page = read_page(archive, boundaries, (offset, page_id))
            document = page_document(page, offset)
            if document is None or any(document[key] != row[key] for key in ("revision_id", "title", "body_sha256")):
                raise ValueError(f"Target revision or article body changed for page {page_id}")
            links, document["is_disambiguation"] = article_links(page.findtext("revision/text") or "")
            targets.append((document, [title for title in links if title != title_key(document["title"])]))

        wanted = {title for _, links in targets for title in links[:CANDIDATE_LINKS]}
        records, _ = index_records(wanted)
        links_by_source, available = build_link_pool(archive, boundaries, records)
        assignments, competitors = choose_competitors(available, links_by_source, targets)

    target_docs = [doc for doc, _ in targets]
    target_ids = {doc["page_id"] for doc in target_docs}
    if len(target_docs) != len(target_ids) or target_ids & set(background):
        raise ValueError("The test targets must be unique and absent from the smoke-test corpus")
    counts = Counter(len(row["linked_competitors"]) for row in assignments)
    corpus_ids = sorted(set(background) | target_ids | competitors.keys())
    report = {
        "purpose": "Pre-scoring corpus and metric for the Finnish Wikipedia self-retrieval pilot",
        "snapshot": fixture["snapshot"],
        "input_sha256": {path.name: sha256(path) for path in (FIXTURE, BACKGROUND, SMOKE_REPORT)},
        "protocol": {
            "candidate_selection": (
                "Read up to the first 24 distinct mainspace-style wikilink titles in the target body. "
                "Keep article and disambiguation links from lists, excluding templates, reference tags "
                "and the ancillary sections removed by the existing body extractor. Ignore section fragments. "
                "Resolve at most one redirect hop. Require extracted prose and exclude the other query "
                "targets from per-target competitor assignments. For disambiguation pages use their "
                "original link order. For other pages rank by a direct link back to the target, then "
                "Jaccard overlap of outgoing link title sets, original link order and numeric page ID. "
                "Choose up to three linked competitors per target."
            ),
            "corpus": (
                "Use the same union of target, linked competitor and smoke-test background page IDs in both "
                "BM25 variants. Deduplicate by page ID. Use the frozen prose extraction rules and verify "
                "the revision and extracted body SHA-256 for every target and linked competitor."
            ),
            "disambiguation": (
                "Keep all 20 frozen targets. Report the pooled primary result plus descriptive breakdowns "
                "for targets with and without the disambiguation template."
            ),
            "primary_metric": "MRR@10",
            "primary_comparison": "Paired lemmatized minus raw BM25 MRR@10 on the valid inflection queries.",
            "control_comparison": (
                "Compare the lemmatization gain on valid inflections with the gain on edit-matched nonwords. "
                "Use exact titles as the reference condition."
            ),
            "condition_reporting": (
                "Report MRR@10 for each of the three conditions and both variants. Give zero credit to a "
                "target outside the top 10 or with a zero score. Use the least favorable tied rank, "
                "consistent with the initial smoke test."
            ),
            "bm25": {"k1": 1.2, "b": 0.75},
        },
        "summary": {
            "target_pages": len(targets),
            "disambiguation_targets": sum(doc["is_disambiguation"] for doc in target_docs),
            "background_pages": len(background),
            "target_counts_by_number_of_linked_competitors": dict(sorted(counts.items())),
            "unique_linked_competitors": len(competitors),
            "linked_competitors_already_in_background": len(competitors.keys() & set(background)),
            "unique_corpus_pages": len(corpus_ids),
        },
        "target_pages": target_docs,
        "linked_competitor_pages": [competitors[page_id] for page_id in sorted(competitors)],
        "target_competitors": assignments,
        "corpus_page_ids": corpus_ids,
    }
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(report["summary"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
