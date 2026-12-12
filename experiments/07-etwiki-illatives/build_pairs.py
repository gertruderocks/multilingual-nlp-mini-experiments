"""Screen short and long illatives, then freeze sense-reviewed pairs and article leads."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import file_digest, sha256
from itertools import product
import json
from pathlib import Path

from build_inputs import Snapshot, XML_SHA1, write_json
from prepare_candidates import INDEX_SHA256, REFERENCE_REVISION, REFERENCE_SHA256, SNAPSHOT, folded, verify_file
from sample_pilot import read_dump_member

REFERENCE_FILES = {
    "et_edt-ud-train.conllu": "b2500587c9e595e268ffc302bf47cd193a0ac597ceb40e5508a1a1cc1dc4d7ac",
    "et_edt-ud-test.conllu": REFERENCE_SHA256,
}
PRIOR_SHA256 = {
    "fixture": "6a435287094ff84becfb2114c3ec344230cd28ba81c8d91e9892e4509fbe8ec3",
    "corpus": "084205c497976cbe20071903d44a20f65378b4864899b7988d1e0f182be57b4c",
}
FORMS = ("short_illative", "long_illative")
SOURCE_KINDS = {"Add": FORMS[0], "Ill": FORMS[1]}
EKI_EXAMPLE = {
    "url": "https://teatmik.eki.ee/teatmik/luhike-sisseutlev/",
    "section": "Kas lühike või pikk sisseütlev?",
    "sentence": "peresse ~ perre võeti koer",
}


def read_forms(references: dict[str, Path]) -> dict:
    forms = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for filename, path in references.items():
        verify_file(path, REFERENCE_FILES[filename])
        sentence_id = sentence = None
        with path.open(encoding="utf-8") as stream:
            for source_line, line in enumerate(stream, 1):
                if line.startswith("# sent_id = "):
                    sentence_id = line.removeprefix("# sent_id = ").strip()
                    sentence = None
                elif line.startswith("# text = "):
                    sentence = line.removeprefix("# text = ").strip()
                if line.startswith("#") or not line.strip():
                    continue
                token_id, word, lemma, pos, _, features, *_ = line.rstrip("\n").split("\t")
                features = dict(item.split("=", 1) for item in features.split("|") if "=" in item)
                kind = SOURCE_KINDS.get(features.get("Case"))
                word, lemma = folded(word), folded(lemma)
                if not (
                    token_id.isdigit() and pos == "NOUN" and features.get("Number") == "Sing"
                    and kind and word.isalpha() and lemma.isalpha()
                    and (kind != "long_illative" or word.endswith("sse"))
                ):
                    continue
                if sentence_id is None or sentence is None:
                    raise ValueError(f"No sentence metadata for {filename}:{source_line}")
                forms[lemma][kind][word].append({
                    "file": filename, "source_line": source_line, "sentence_id": sentence_id,
                    "token_id": int(token_id), "sentence": sentence,
                })
    return forms


def family_diagnostic(snapshot: Snapshot) -> dict:
    redirect_id = snapshot.ids_by_title["Pere"]
    offset = snapshot.records[redirect_id]
    source = read_dump_member(snapshot.archive, offset, snapshot.stops[offset])[redirect_id]
    redirect = source.find("redirect")
    if redirect is None or redirect.get("title") != "Perekond":
        raise ValueError("Expected the pinned Pere redirect to Perekond")
    article, reason = snapshot.get_article(snapshot.ids_by_title["Perekond"])
    if article is None:
        raise ValueError(f"The EKI example has no usable target lead: {reason}")
    return {
        "lemma": "pere", "short": "perre", "long": "peresse", "source": "eki_example",
        "article": article, "redirect": {"page_id": redirect_id, "title": "Pere"},
        "attestations": {kind: [EKI_EXAMPLE] for kind in FORMS},
    }


def screen(snapshot: Snapshot, forms: dict) -> dict:
    titles = defaultdict(list)
    for title, page_id in snapshot.ids_by_title.items():
        if folded(title) in forms:
            titles[folded(title)].append(page_id)

    candidates, excluded = [], []
    lemmas_with_pairs = 0
    for lemma, variants in sorted(forms.items()):
        pairs = [(short, long) for short, long in product(*(sorted(variants.get(kind, {})) for kind in FORMS))
                 if len(short) < len(long)]
        if not pairs:
            continue
        lemmas_with_pairs += 1
        for page_id in sorted(titles[lemma]):
            article, reason = snapshot.get_article(page_id)
            for short, long in pairs:
                identity = {"lemma": lemma, "short": short, "long": long}
                if article is None:
                    excluded.append({**identity, "page_id": page_id, "reason": reason})
                    continue
                candidates.append({
                    **identity, "source": "treebank", "article": article,
                    "attestations": {kind: variants[kind][form] for kind, form in zip(FORMS, (short, long), strict=True)},
                })

    return {
        "reference": {"revision": REFERENCE_REVISION, "sha256": REFERENCE_FILES},
        "snapshot": {"date": SNAPSHOT, "index_sha256": INDEX_SHA256, "xml_sha1": XML_SHA1},
        "screening": {
            "treebank_lemmas_with_pairs": lemmas_with_pairs,
            "treebank_pairs_with_title": len(candidates) + len(excluded),
            "eligible_treebank_pairs": len(candidates),
            "article_exclusions": excluded,
        },
        "candidates": [*candidates, family_diagnostic(snapshot)],
    }


def select(packet: dict, reviews: list[dict]) -> tuple[list[dict], list[dict]]:
    reviews_by_pair = {(row["page_id"], row["short"], row["long"]): row for row in reviews}
    if len(reviews_by_pair) != len(reviews):
        raise ValueError("Duplicate sense review")
    targets, articles, used = [], [], set()
    for row in packet["candidates"]:
        article = row["article"]
        key = article["page_id"], row["short"], row["long"]
        review = reviews_by_pair.pop(key, None)
        if review is None or review["decision"] not in {"include", "exclude"} or not review["reason"].strip():
            raise ValueError(f"Missing or invalid sense review for {key}")
        if review["decision"] == "exclude" or row["lemma"] in used:
            continue
        evidence = {}
        for kind, field in zip(FORMS, ("short_attestation", "long_attestation"), strict=True):
            if row["source"] == "eki_example":
                evidence[kind], = row["attestations"][kind]
                continue
            selected = review[field]
            matches = [
                item for item in row["attestations"][kind]
                if item["file"] == selected["file"] and item["source_line"] == selected["source_line"]
            ]
            if len(matches) != 1:
                raise ValueError(f"Invalid attestation selection for {kind} in {key}")
            evidence[kind] = {name: value for name, value in matches[0].items() if name != "sentence"}
        targets.append({
            "page_id": article["page_id"], "title": article["title"], "lemma": row["lemma"],
            "source": row["source"], "queries": dict(zip(FORMS, key[1:], strict=True)),
            "attestations": evidence, "sense_note": review["reason"],
            **({"redirect": row["redirect"]} if "redirect" in row else {}),
        })
        articles.append(article)
        used.add(row["lemma"])
    if reviews_by_pair:
        raise ValueError(f"Reviews refer to unknown pairs: {sorted(reviews_by_pair)}")
    if not targets:
        raise ValueError("No pairs passed the sense review")
    return targets, articles


def extend_corpus(prior_fixture: Path, prior_corpus: Path, articles: list[dict]) -> tuple[list[dict], list[dict]]:
    verify_file(prior_fixture, PRIOR_SHA256["fixture"])
    verify_file(prior_corpus, PRIOR_SHA256["corpus"])
    previous = json.loads(prior_fixture.read_text(encoding="utf-8"))
    documents = {document["page_id"]: document for document in previous["documents"]}
    with prior_corpus.open(encoding="utf-8") as stream:
        records = {record["page_id"]: record for record in map(json.loads, stream)}
    for article in articles:
        pid = article["page_id"]
        record = {key: article[key] for key in ("page_id", "revision_id", "title", "prose")}
        if pid in records:
            if records[pid] != record:
                raise ValueError(f"Target lead differs from the #5 corpus: {pid}")
            continue
        records[pid] = record
        documents[pid] = {
            **{key: article[key] for key in ("page_id", "revision_id", "title", "offset")},
            "lead_sha256": sha256(article["prose"].encode("utf-8")).hexdigest(),
            "source": "exp07_target",
        }
    ids = sorted(records)
    return [documents[pid] for pid in ids], [records[pid] for pid in ids]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "test", "index", "dump", "prior_fixture", "prior_corpus", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--reviews", type=Path, help="Sense decisions for freezing the pairs")
    parser.add_argument("--corpus", type=Path, help="Private JSONL output for the combined corpus")
    args = parser.parse_args()
    if bool(args.reviews) != bool(args.corpus):
        parser.error("--reviews and --corpus must be supplied together")
    if args.output.exists() or (args.corpus and args.corpus.exists()):
        parser.error("output paths must be new files")
    if args.corpus and args.output.resolve() == args.corpus.resolve():
        parser.error("the manifest and corpus need different output paths")

    forms = read_forms(dict(zip(REFERENCE_FILES, (args.train, args.test), strict=True)))
    verify_file(args.index, INDEX_SHA256)
    with args.dump.open("rb") as archive:
        if file_digest(archive, "sha1").hexdigest() != XML_SHA1:
            raise ValueError("Wikipedia XML does not match the pinned snapshot")
        packet = screen(Snapshot(archive, args.index, args.dump.stat().st_size), forms)
    if args.reviews is None:
        write_json(args.output, packet)
        return

    reviews = json.loads(args.reviews.read_text(encoding="utf-8"))
    targets, articles = select(packet, reviews)
    documents, corpus = extend_corpus(args.prior_fixture, args.prior_corpus, articles)
    with args.corpus.open("x", encoding="utf-8") as stream:
        for article in corpus:
            stream.write(json.dumps(article, ensure_ascii=False) + "\n")
    write_json(args.output, {
        **{key: value for key, value in packet.items() if key != "candidates"},
        "prior_sha256": PRIOR_SHA256,
        "targets": targets,
        "documents": documents,
    })


if __name__ == "__main__":
    main()
