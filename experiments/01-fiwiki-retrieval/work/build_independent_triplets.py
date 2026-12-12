from __future__ import annotations

import bz2
from collections import Counter, defaultdict
from functools import cache
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import pyvoikko

from extract_pilot_prose import extract_record, folded, tokens, verify_markup_rules
from query_edits import (
    CONSONANTS, CONTROL_ATTEMPTS, SEED, VOWELS, align, display_case, edit_positions,
    matched_nonword, operation_counts,
)
from sample_pilot import (
    DOWNLOADS, DUMP_NAME, INDEX_NAME, PROJECT, SOURCE,
    page_rank, read_dump_member, verify_snapshot,
)

REFERENCE_COMMIT = "0eb47468cf2a4eb37c6f7ff35ec28cc525e82746"
REFERENCE_URL = "https://github.com/UniversalDependencies/UD_Finnish-FTB"
REFERENCE_HASHES = {
    "fi_ftb-ud-train.conllu": "cc8c5290f26d16219c97f587a68ccfd86e2f3a4232998eb0d523642a316a1ce9",
    "fi_ftb-ud-dev.conllu": "676c3e0d09f2ee6c23ab8e8fef4dad86e56693beb742c1a9b2761e36bbac5c4c",
    "fi_ftb-ud-test.conllu": "f7b738e86bf79c4c2db18ad8141649b175846d9f57c452ac1ca8671cc34f954e",
}
DEPENDENCIES = {"mwparserfromhell": "0.7.2", "pyvoikko": "0.6", "kfst": "4.3.3", "immutables": "0.21"}
VOIKKO_SHA256 = "1f7e05939444c5a4654f8dddffb764743bf892060aac5c277ecc6692873d6440"
PILOT = PROJECT / "fiwiki-20261201-pilot-manifest.json"
EXPANSION = PROJECT / "fiwiki-20261201-expanded-screen.json"
TARGET_TRIPLETS = 20


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_reference() -> tuple[dict, set[str]]:
    nominatives = defaultdict(list)
    inessives = defaultdict(lambda: defaultdict(list))
    vocabulary = set()
    for filename, expected in REFERENCE_HASHES.items():
        path = DOWNLOADS / "reference-ftb" / filename
        if file_sha256(path) != expected:
            raise ValueError(f"Reference checksum mismatch for {filename}")
        with path.open(encoding="utf-8") as source:
            sentence_id = None
            for line in source:
                if not line.strip():
                    sentence_id = None
                    continue
                if line.startswith("# sent_id = "):
                    sentence_id = line.removeprefix("# sent_id = ").strip()
                    continue
                if line.startswith("#"):
                    continue
                fields = line.rstrip("\n").split("\t")
                if len(fields) != 10 or sentence_id is None:
                    raise ValueError(f"Invalid CoNLL-U row in {filename}")
                token_id, surface, base, upos, _, features, *_ = fields
                form, lemma = folded(surface), folded(base)
                vocabulary.update((form, lemma))
                if not (token_id.isdigit() and upos == "NOUN" and form.isalpha() and lemma.isalpha()):
                    continue
                evidence = {
                    "file": filename, "sentence_id": sentence_id, "token_id": int(token_id),
                    "form": surface, "lemma": base, "upos": upos, "features": features,
                }
                if "Case=Nom|Number=Sing" == features and form == lemma:
                    nominatives[lemma].append(evidence)
                elif "Case=Ine|Number=Sing" == features and form != lemma:
                    inessives[lemma][form].append(evidence)

    pairs = {}
    for lemma, variants in inessives.items():
        if len(variants) == 1 and lemma in nominatives:
            (inflected, attestations), = variants.items()
            pairs[lemma] = {
                "inflected": inflected,
                "nominative_evidence": nominatives[lemma][0],
                "nominative_attestations": len(nominatives[lemma]),
                "inessive_evidence": attestations[0],
                "inessive_attestations": len(attestations),
            }
    return pairs, vocabulary


def find_ranked_titles(
    reference_lemmas: set[str], prior_ids: set[int], expected_index_rows: int
) -> tuple[list[tuple[int, int]], dict[int, int]]:
    candidates = []
    offsets = set()
    index_rows = 0
    with bz2.open(SOURCE / INDEX_NAME, "rb") as index:
        for line in index:
            offset_raw, page_id_raw, title_raw = line.rstrip(b"\n").split(b":", 2)
            offset = int(offset_raw)
            index_rows += 1
            offsets.add(offset)
            title = title_raw.decode("utf-8")
            if title.isalpha() and folded(title) in reference_lemmas:
                page_id = int(page_id_raw)
                if page_id not in prior_ids:
                    candidates.append((offset, page_id))

    if index_rows != expected_index_rows:
        raise ValueError("Snapshot row count changed")
    starts = sorted(offsets)
    stops = starts[1:] + [(SOURCE / DUMP_NAME).stat().st_size]
    return sorted(candidates, key=page_rank), dict(zip(starts, stops, strict=True))


@cache
def recognized_by_voikko(word: str) -> bool:
    return any(pyvoikko.analyse(spelling) for spelling in dict.fromkeys((folded(word), word)))


def select_triplets(pilot: dict, expanded: dict, pairs: dict, vocabulary: set[str]) -> tuple[list, dict]:
    prior_ids = {row["page_id"] for batch in (pilot, expanded) for row in batch["articles"]}
    cutoff = (expanded["articles"][-1]["multistream_offset_bytes"], expanded["articles"][-1]["page_id"])
    candidates, boundaries = find_ranked_titles(set(pairs), prior_ids, pilot["sampling"]["index_rows"])
    candidates = [candidate for candidate in candidates if page_rank(candidate) > page_rank(cutoff)]

    def locally_recognized(word: str) -> bool:
        return folded(word) in vocabulary or recognized_by_voikko(word)

    exclusions = Counter()
    items = []
    with (SOURCE / DUMP_NAME).open("rb") as archive:
        for rank, (offset, page_id) in enumerate(candidates, 1):
            page = read_dump_member(archive, offset, boundaries[offset])[page_id]
            if page.findtext("ns") != "0":
                exclusions["outside_main_namespace"] += 1
                continue
            if page.find("redirect") is not None:
                exclusions["redirect"] += 1
                continue
            revision = page.find("revision")
            wikitext = "" if revision is None else revision.findtext("text") or ""
            if not wikitext.strip():
                exclusions["missing_or_empty_revision_text"] += 1
                continue
            title = page.findtext("title", "")
            lemma = folded(title)
            if lemma not in pairs or not title.isalpha():
                raise ValueError(f"Index title and revision title disagree for page {page_id}")
            if title != display_case(lemma, title):
                exclusions["case_pattern_outside_title_scope"] += 1
                continue
            pair = pairs[lemma]
            inflected = display_case(pair["inflected"], title)
            extracted = extract_record({"title": title, "wikitext": wikitext})
            body = "\n\n".join(extracted["prose"])
            body_tokens = Counter(folded(word) for word in tokens(body))
            if not body_tokens[lemma]:
                exclusions["exact_title_missing_from_target_prose"] += 1
                continue
            if body_tokens[pair["inflected"]]:
                exclusions["inflected_token_already_occurs_in_target_prose"] += 1
                continue
            control = matched_nonword(title, inflected, page_id, body_tokens, locally_recognized)
            if control is None:
                exclusions["no_matched_nonword_within_attempt_limit"] += 1
                continue
            revision_id = int(revision.findtext("id", ""))
            items.append({
                "page_id": page_id,
                "revision_id": revision_id,
                "revision_url": f"https://fi.wikipedia.org/w/index.php?oldid={revision_id}",
                "title": title,
                "multistream_offset_bytes": offset,
                "rank_among_reference_matched_titles": rank,
                "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                "body_token_count": sum(body_tokens.values()),
                "queries": {
                    "exact_title": {
                        "word": title, "lemma": lemma, "case": "nominative", "number": "singular",
                        "body_token_occurrences": body_tokens[lemma],
                        "reference_attestations": pair["nominative_attestations"],
                        "reference_evidence": pair["nominative_evidence"],
                    },
                    "finnish_inflection": {
                        "word": inflected, "lemma": lemma, "case": "inessive", "number": "singular",
                        "body_token_occurrences": 0,
                        "reference_attestations": pair["inessive_attestations"],
                        "reference_evidence": pair["inessive_evidence"],
                    },
                    "matched_nonword": control,
                },
            })
            if len(items) == TARGET_TRIPLETS:
                break

    examined = len(items) + sum(exclusions.values())
    selection = {
        "prior_eligible_pages": len(prior_ids),
        "prior_index_cutoff_rank": expanded["sampling"]["last_accepted_index_rank"],
        "reference_noun_lemmas": len(pairs),
        "reference_matched_index_rows_after_cutoff": len(candidates),
        "reference_matched_index_rows_examined": examined,
        "excluded": dict(sorted(exclusions.items())),
        "requested_triplets": TARGET_TRIPLETS,
        "selected_triplets": len(items),
    }
    if not items or (examined != len(candidates) and len(items) != TARGET_TRIPLETS):
        raise ValueError("Selection accounting does not reconcile")
    for key in "page_id", "revision_id", "title":
        if len({item[key] for item in items}) != len(items):
            raise ValueError(f"Duplicate {key} in independent triplets")
    if {item["page_id"] for item in items} & prior_ids:
        raise ValueError("Independent selection includes a prior pilot page")
    for item in items:
        queries = item["queries"]
        base, inflected, control = (
            folded(queries[condition]["word"])
            for condition in ("exact_title", "finnish_inflection", "matched_nonword")
        )
        valid_edit, control_edit = align(base, inflected), align(base, control)
        if (len({base, inflected, control}) != 3 or locally_recognized(control)
                or operation_counts(valid_edit) != operation_counts(control_edit)
                or edit_positions(valid_edit) != edit_positions(control_edit)):
            raise ValueError(f"Invalid matched query triplet on page {item['page_id']}")
    return items, selection


def main() -> None:
    for package, expected in DEPENDENCIES.items():
        if version(package) != expected:
            raise ValueError(f"Dependency version mismatch for {package}")
    if file_sha256(DOWNLOADS / "reference-wheels" / "pyvoikko-0.6-py3-none-any.whl") != VOIKKO_SHA256:
        raise ValueError("PyVoikko wheel checksum mismatch")
    if not recognized_by_voikko("talossa") or recognized_by_voikko("taloxxu"):
        raise ValueError("PyVoikko failed its recognition check")
    verify_snapshot()
    verify_markup_rules()
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))
    expanded = json.loads(EXPANSION.read_text(encoding="utf-8"))
    if (pilot["snapshot"] != expanded["snapshot"]
            or PILOT.name not in expanded["inputs"]
            or expanded["inputs"][PILOT.name] != file_sha256(PILOT)):
        raise ValueError("The earlier pilot provenance does not match")
    pairs, vocabulary = read_reference()
    items, selection = select_triplets(pilot, expanded, pairs, vocabulary)
    if any(module.split(".")[0] == "pyomorfi" for module in sys.modules):
        raise ValueError("PyOmorfi must be absent from independent fixture selection")
    result = {
        "purpose": "Independent query selection pilot for Finnish Wikipedia title-to-article retrieval",
        "snapshot": pilot["snapshot"],
        "inputs": {path.name: file_sha256(path) for path in (PILOT, EXPANSION)},
        "reference": {
            "name": "UD Finnish-FTB / FinnTreeBank 1",
            "release": "r2.18",
            "commit": REFERENCE_COMMIT,
            "source_url": f"{REFERENCE_URL}/tree/{REFERENCE_COMMIT}",
            "license": "CC BY 4.0",
            "files_sha256": REFERENCE_HASHES,
        },
        "selection": selection,
        "method": {
            "article_selection": (
                "Filter the snapshot index to single alphabetic titles that casefold to a reference noun lemma. "
                "Exclude the first 540 eligible pages from the previous draws and any index row before their "
                "seeded cutoff. In the same SHA-256 order, verify records against the dump and take the first "
                "20 passing pages or all passing pages if fewer qualify."
            ),
            "title_scope": "Single alphabetic common-noun title with an exact token in its extracted prose.",
            "morphology": (
                "Require manually annotated NOUN tokens with features Case=Nom|Number=Sing and "
                "Case=Ine|Number=Sing in UD Finnish-FTB. Nominative form must equal the lemma after NFC "
                "casefolding. Require a single distinct attested inessive form per lemma. The valid inflection "
                "must differ from the title and be absent as an exact token from its extracted prose."
            ),
            "control": (
                "Retain the inflection's NFC-casefolded Levenshtein distance, edit type counts and edit "
                "positions. Replace characters introduced by the inflection with different letters of the "
                "same vowel or consonant class. Take the first control absent from target prose and the "
                "reference vocabulary (surface forms and lemmas) and rejected by PyVoikko's voikko-fi "
                "transducer in its display spelling and casefolded spelling."
            ),
            "alignment_tie_break": "On equal cost, prefer match or substitution, then deletion, then insertion.",
            "offset_convention": "Zero-based offsets in the NFC-casefolded title.",
            "seed": SEED,
            "max_control_attempts_per_item": CONTROL_ATTEMPTS,
            "letter_choices": {"vowels": VOWELS, "consonants": CONSONANTS},
            "dependencies": DEPENDENCIES,
            "pyvoikko_wheel_sha256": VOIKKO_SHA256,
            "prose_and_tokenization": {
                field: expanded["methods"][field] for field in (
                    "prose", "exact_overlap", "excluded_sections", "excluded_tag_names",
                    "excluded_link_namespaces", "token_pattern",
                )
            },
            "interpretation": (
                "The reference and nonword screen run without PyOmorfi. Preserve every selected item "
                "including any later PyOmorfi misses and ambiguous analyses. PyVoikko rejection is a "
                "lexicon-based check with limited coverage. The targeted sample covers single-word "
                "common nouns with attested singular inessives. This fixture contains no retrieval results."
            ),
        },
        "items": items,
    }
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(json.dumps(selection, ensure_ascii=False))
    for item in items[:8]:
        print(" / ".join(query["word"] for query in item["queries"].values()))


if __name__ == "__main__":
    main()
