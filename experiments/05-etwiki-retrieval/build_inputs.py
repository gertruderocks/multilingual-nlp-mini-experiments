"""Screen Estonian Wikipedia candidates and build the fixed BM25 inputs."""
from __future__ import annotations

import argparse
import bz2
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path

import mwparserfromhell
from mwparserfromhell.nodes import Heading
from mwparserfromhell.wikicode import Wikicode

from control_words import matched_control
from extract_pilot_prose import SKIP_TAGS, extract_prose, tokens
from prepare_candidates import folded, prepare
from sample_pilot import read_dump_member

XML_SHA1 = "e5e1718c2800888d98c9a84e5c00dd6b056a8e85"
SEED = "etwiki-exp05"
PER_GROUP = 6
BACKGROUND_SIZE = 64
GROUPS = ("adds_s", "other_change")
DISAMBIGUATION = {"täpsustus", "täpsustuslehekülg", "disambig"}


def stable_key(value: str) -> bytes:
    return sha256(f"{SEED}:{value}".encode("utf-8")).digest()


def write_json(path: Path, content: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


class Snapshot:
    def __init__(self, archive, index: Path, size: int) -> None:
        self.archive = archive
        self.records = {}
        self.ids_by_title = {}
        with bz2.open(index, "rt", encoding="utf-8") as stream:
            for line in stream:
                offset, page_id, title = line.rstrip("\n").split(":", 2)
                self.records[int(page_id)] = int(offset)
                self.ids_by_title[title] = int(page_id)
        starts = sorted(set(self.records.values()))
        self.stops = dict(zip(starts, starts[1:] + [size], strict=True))

    def get_article(self, page_id: int) -> tuple[dict | None, str | None]:
        offset = self.records[page_id]
        page = read_dump_member(self.archive, offset, self.stops[offset])[page_id]
        if page.findtext("ns") != "0":
            return None, "outside_article_namespace"
        if page.find("redirect") is not None:
            return None, "redirect"
        code = mwparserfromhell.parse(page.findtext("revision/text") or "")
        if any(folded(str(node.name).strip()) in DISAMBIGUATION
               for node in code.filter_templates(recursive=False)):
            return None, "disambiguation"
        nodes = []
        for node in code.nodes:
            if isinstance(node, Heading):
                break
            nodes.append(node)
        lead = Wikicode(nodes)
        for template in reversed(lead.filter_templates(recursive=False)):
            lead.remove(template)
        for tag in reversed(lead.filter_tags()):
            if folded(str(tag.tag).strip()) in SKIP_TAGS:
                lead.remove(tag)
        for link in reversed(lead.filter_wikilinks()):
            if ":" in str(link.title).strip().lstrip(":"):
                lead.remove(link)
        text = "\n\n".join(extract_prose(str(lead)))
        if not text:
            return None, "empty_lead"
        links = {}
        for link in lead.filter_wikilinks():
            title = " ".join(str(link.title).split("#", 1)[0].replace("_", " ").split())
            title = title.lstrip(":")
            linked_id = self.ids_by_title.get(title[:1].upper() + title[1:])
            if linked_id is not None:
                links[linked_id] = None
        return {
            "page_id": page_id,
            "revision_id": int(page.findtext("revision/id", "")),
            "title": page.findtext("title", ""),
            "offset": offset,
            "prose": text,
            "links": list(links),
        }, None


def reference_details(reference: Path) -> tuple[dict, set[str]]:
    sentences, vocabulary = {}, set()
    sentence_id = None
    with reference.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("# sent_id = "):
                sentence_id = line.removeprefix("# sent_id = ").strip()
            elif line.startswith("# text = "):
                sentences[sentence_id] = line.removeprefix("# text = ").strip()
            elif not line.startswith("#") and line.strip():
                token_id, form, lemma, *_ = line.rstrip("\n").split("\t")
                if token_id.isdigit():
                    vocabulary.update((folded(form), folded(lemma)))
    return sentences, vocabulary


def screen(snapshot: Snapshot, reference: Path, prepared: dict) -> dict:
    sentences, vocabulary = reference_details(reference)
    rejected, eligible = Counter(), []
    for item in prepared["candidates"]:
        for match in item["title_matches"]:
            page_id = match["page_id"]
            article, reason = snapshot.get_article(page_id)
            if reason:
                rejected[reason] += 1
                continue
            lead_tokens = {folded(token) for token in tokens(article["prose"])}
            if item["lemma"] not in lead_tokens:
                rejected["title_absent_in_lead"] += 1
                continue
            if item["form"] in lead_tokens:
                rejected["inflection_present_in_lead"] += 1
                continue
            control = matched_control(article["title"], item["form"], page_id, lead_tokens, vocabulary)
            if control is None:
                rejected["no_matched_control"] += 1
                continue
            eligible.append({
                **{key: item[key] for key in ("lemma", "form", "spelling_change")},
                "article": article,
                "control": control,
                "attestations": [
                    {**attestation, "sentence": sentences[attestation["sentence_id"]]}
                    for attestation in item["attestations"]
                ],
            })
    eligible.sort(key=lambda row: (
        GROUPS.index(row["spelling_change"]),
        stable_key(f'{row["article"]["page_id"]}:{row["form"]}'),
    ))
    return {"excluded": dict(sorted(rejected.items())), "eligible": eligible}


def select_targets(packet: dict, reviews: list[dict]) -> tuple[list[dict], list[dict], dict]:
    decisions = {(row["page_id"], row["form"]): row for row in reviews}
    if len(decisions) != len(reviews):
        raise ValueError("Repeated candidate in sense review")
    articles, targets = [], []
    counts = Counter()
    used_ids, used_forms = set(), set()
    for row in packet["eligible"]:
        article, form, group = row["article"], row["form"], row["spelling_change"]
        page_id = article["page_id"]
        if counts[group] == PER_GROUP or page_id in used_ids or form in used_forms:
            continue
        review = decisions.get((page_id, form))
        if review is None or not review["reason"].strip():
            raise ValueError(f"Missing sense decision for {article['title']} / {form}")
        if review["decision"] == "exclude":
            continue
        if review["decision"] != "include":
            raise ValueError(f"Unknown sense decision for {article['title']} / {form}")
        attestation = next(
            (item for item in row["attestations"] if item["source_line"] == review["source_line"]), None
        )
        if attestation is None:
            raise ValueError(f"Sense review cites a different form for {article['title']} / {form}")
        articles.append(article)
        queries = {
            "exact_title": article["title"],
            "estonian_inflection": form,
            "matched_nonword": row["control"]["word"],
        }
        targets.append({
            "page_id": page_id,
            "title": article["title"],
            "lemma": row["lemma"],
            "spelling_change": group,
            "attestation": {key: attestation[key] for key in ("sentence_id", "token_id", "source_line")},
            "sense_note": review["reason"],
            "queries": queries,
            "control": row["control"],
        })
        counts[group] += 1
        used_ids.add(page_id)
        used_forms.add(form)
    return articles, targets, dict(counts)


def assemble_corpus(snapshot: Snapshot, target_articles: list[dict]) -> tuple[dict, list[dict]]:
    articles = {article["page_id"]: (article, "target") for article in target_articles}
    linked_assignments = []
    for target in target_articles:
        chosen = []
        for page_id in target["links"]:
            if page_id in articles:
                continue
            article, _ = snapshot.get_article(page_id)
            if article:
                articles[page_id] = (article, "linked")
                chosen.append(page_id)
            if len(chosen) == 2:
                break
        linked_assignments.append({"target_page_id": target["page_id"], "linked_pages": chosen})
    background, skipped = [], Counter()
    for page_id in sorted(snapshot.records, key=lambda page: stable_key(f"background:{page}")):
        if page_id in articles:
            continue
        article, reason = snapshot.get_article(page_id)
        if reason:
            skipped[reason] += 1
            continue
        articles[page_id] = (article, "background")
        background.append(page_id)
        if len(background) == BACKGROUND_SIZE:
            break
    if len(background) != BACKGROUND_SIZE:
        raise ValueError("Not enough background articles in the snapshot")
    documents, corpus = [], []
    for _, (article, source) in sorted(articles.items()):
        record = {key: article[key] for key in ("page_id", "revision_id", "title", "prose")}
        corpus.append(record)
        documents.append({
            **{key: record[key] for key in ("page_id", "revision_id", "title")},
            "offset": article["offset"],
            "lead_sha256": sha256(record["prose"].encode("utf-8")).hexdigest(),
            "source": source,
        })
    return {
        "documents": documents,
        "linked_assignments": linked_assignments,
        "background_page_ids": background,
        "background_exclusions": dict(sorted(skipped.items())),
        "corpus_counts": dict(Counter(row["source"] for row in documents)),
    }, corpus


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("index", type=Path)
    parser.add_argument("dump", type=Path)
    parser.add_argument("output", type=Path, help="Review packet or frozen input manifest")
    parser.add_argument("--reviews", type=Path, help="Sense decisions for freezing")
    parser.add_argument("--corpus", type=Path, help="Private output JSONL used for scoring")
    args = parser.parse_args()
    if bool(args.reviews) != bool(args.corpus):
        parser.error("--reviews and --corpus must be supplied together")
    if args.output.exists() or (args.corpus and args.corpus.exists()):
        parser.error("output paths must be new files")
    if args.corpus and args.output.resolve() == args.corpus.resolve():
        parser.error("the manifest and corpus need different output paths")
    prepared = prepare(args.reference, args.index)
    with args.dump.open("rb") as archive:
        if file_digest(archive, "sha1").hexdigest() != XML_SHA1:
            raise ValueError("Wikipedia XML does not match the pinned snapshot")
        snapshot = Snapshot(archive, args.index, args.dump.stat().st_size)
        packet = screen(snapshot, args.reference, prepared)
        if args.reviews is None:
            write_json(args.output, packet)
            return
        reviews = json.loads(args.reviews.read_text(encoding="utf-8"))
        target_articles, targets, group_counts = select_targets(packet, reviews)
        if not targets:
            raise ValueError("No eligible targets passed sense screening")
        manifest, corpus = assemble_corpus(snapshot, target_articles)
    write_json(args.output, {
        "reference": prepared["reference"],
        "snapshot": {**prepared["snapshot"], "xml_sha1": XML_SHA1},
        "seed": SEED,
        "target_group_counts": group_counts,
        "exclusions_before_sense_review": packet["excluded"],
        "targets": targets,
        **manifest,
    })
    with args.corpus.open("x", encoding="utf-8") as stream:
        for article in corpus:
            stream.write(json.dumps(article, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
