from __future__ import annotations

import bz2
from collections import Counter
from functools import cache
import hashlib
import json
import math
from pathlib import Path
from sys import argv

from extract_pilot_prose import extract_record, folded, tokens, verify_markup_rules
from query_edits import (
    CONSONANTS, CONTROL_ATTEMPTS, SEED, VOWELS, align, display_case, edit_positions,
    matched_nonword, operation_counts,
)
from sample_pilot import DUMP_NAME, INDEX_NAME, PROJECT, SOURCE, read_dump_member, verify_snapshot
from screen_additional_articles import fingerprint
from screen_pilot import NominalReading, analyzer, nominal_readings

EXPANSION = PROJECT / "fiwiki-20261201-expanded-screen.json"


@cache
def recognized_analyses(word: str):
    results = {}
    for spelling in dict.fromkeys((word, folded(word))):
        for analysis in analyzer.analyse(spelling):
            if math.isfinite(analysis.weight) and "[GUESS=" not in analysis.raw:
                results[analysis.raw] = analysis
    return tuple(results.values())


def unambiguous_noun(word: str, lemma: str, case: str) -> bool:
    analyses = [
        item for item in recognized_analyses(word)
        if not item.misc.get("Derivation") and not item.ufeats.get("Style")
    ]
    lexical_readings = {
        (tuple(folded(lemma) for lemma in item.lemmas), item.upos) for item in analyses
    }
    nominal = set(nominal_readings(word)) | set(nominal_readings(folded(word)))
    return (
        lexical_readings == {((lemma,), "NOUN")}
        and nominal == {NominalReading(lemma, "NOUN", case, "Sing")}
    )


def generated_inessives(lemma: str, title: str) -> list[str]:
    form = analyzer.generate(f"[WORD_ID={lemma}][UPOS=NOUN][NUM=SG][CASE=INE]")
    if not form:
        return []
    candidates = {display_case(item, title) for item in form.split("/") if item.isalpha()}
    return sorted(
        candidate for candidate in candidates
        if folded(candidate) != folded(title) and unambiguous_noun(candidate, lemma, "Ine")
    )


def read_verified_body(row: dict, archive, boundaries: dict[int, int]) -> dict:
    offset = row["multistream_offset_bytes"]
    page = read_dump_member(archive, offset, boundaries[offset])[row["page_id"]]
    revision_id = int(page.findtext("revision/id", ""))
    if page.findtext("title") != row["title"] or revision_id != row["revision_id"]:
        raise ValueError(f"Target page or revision mismatch for {row['page_id']}")
    extracted = extract_record({**row, "wikitext": page.findtext("revision/text", "")})
    if not extracted["all_title_tokens_present"] or not extracted["prose"]:
        raise ValueError(f"Previously verified title token no longer matches {row['page_id']}")
    return extracted


def build_triplets(expanded: dict) -> tuple[list[dict], dict]:
    rows = [row for row in expanded["articles"]
            if row["all_title_tokens_present"] and row["title"].isalpha()]
    with bz2.open(SOURCE / INDEX_NAME, "rb") as index:
        offsets = sorted({int(line.split(b":", 1)[0]) for line in index})
    dump_path = SOURCE / DUMP_NAME
    boundaries = dict(zip(offsets, offsets[1:] + [dump_path.stat().st_size], strict=True))

    excluded = Counter()
    items = []
    with dump_path.open("rb") as archive:
        for row in rows:
            title = row["title"]
            lemma = folded(title)
            if not unambiguous_noun(title, lemma, "Nom"):
                excluded["no_unambiguous_nominative_singular_common_noun"] += 1
                continue
            inflections = generated_inessives(lemma, title)
            if len(inflections) != 1:
                excluded["no_unique_verified_inessive_singular_form"] += 1
                continue
            inflected, = inflections
            body = read_verified_body(row, archive, boundaries)
            body_tokens = Counter(folded(t) for paragraph in body["prose"] for t in tokens(paragraph))
            if not body_tokens[lemma]:
                raise ValueError("Exact baseline lookup failed")
            if body_tokens[folded(inflected)]:
                excluded["inflected_token_already_occurs_in_target_prose"] += 1
                continue
            control = matched_nonword(
                title, inflected, row["page_id"], body_tokens,
                lambda word: bool(recognized_analyses(word)),
            )
            if control is None:
                excluded["no_matched_nonword_within_attempt_limit"] += 1
                continue
            items.append({
                "page_id": row["page_id"],
                "revision_id": row["revision_id"],
                "revision_url": row["revision_url"],
                "title": title,
                "multistream_offset_bytes": row["multistream_offset_bytes"],
                "eligible_draw_position": row["eligible_draw_position"],
                "body_sha256": hashlib.sha256("\n\n".join(body["prose"]).encode("utf-8")).hexdigest(),
                "queries": {
                    "exact_title": {
                        "word": title, "lemma": lemma, "case": "nominative", "number": "singular",
                        "body_token_occurrences": body_tokens[lemma],
                    },
                    "finnish_inflection": {
                        "word": inflected, "lemma": lemma, "case": "inessive", "number": "singular",
                        "body_token_occurrences": 0,
                    },
                    "matched_nonword": control,
                },
            })

    if len(items) + sum(excluded.values()) != len(rows):
        raise ValueError("Eligibility counts do not reconcile")
    if len({item["page_id"] for item in items}) != len(items):
        raise ValueError("Duplicate target pages")
    return items, {"single_word_exact_title_sources": len(rows), "selected_triplets": len(items), "excluded": dict(sorted(excluded.items()))}


def validate_triplets(items: list[dict]) -> None:
    if not items:
        raise ValueError("No triplets met the pilot rules")
    for item in items:
        original = item["queries"]["exact_title"]["word"]
        inflected = item["queries"]["finnish_inflection"]["word"]
        matched = item["queries"]["matched_nonword"]["word"]
        if len({folded(original), folded(inflected), folded(matched)}) != 3:
            raise ValueError("All query conditions must differ")
        morph_edit = align(folded(original), folded(inflected))
        control_edit = align(folded(original), folded(matched))
        if (operation_counts(morph_edit) != operation_counts(control_edit)
                or edit_positions(morph_edit) != edit_positions(control_edit)):
            raise ValueError("The two edited queries do not have the same alignment profile")
        if recognized_analyses(matched):
            raise ValueError("Matched edit has a recognized analysis")


def main() -> None:
    verify_snapshot()
    verify_markup_rules()
    assert operation_counts(align("lääke", "lääkkeessä")) == {"insert": 5, "delete": 0, "substitute": 0}
    with EXPANSION.open(encoding="utf-8") as source:
        expanded = json.load(source)
    items, selection = build_triplets(expanded)
    validate_triplets(items)
    fixture = {
        "purpose": "Controlled Finnish Wikipedia title-to-article retrieval pilot",
        "snapshot": expanded["snapshot"],
        "inputs": {EXPANSION.name: fingerprint(EXPANSION)},
        "selection": selection,
        "method": {
            "title_scope": "All eligible single alphabetic word titles with an exact body token from the 500-article expanded screen.",
            "morphology": "Generate an inessive singular common noun from an unambiguous nominative singular title. Re-analyze both forms, preserving the same lemma, and require a unique inflected surface form.",
            "control": "Use the character alignment from title to inflection. Preserve untouched characters and edit offsets. For insertions and substitutions, replace the introduced letter with a different vowel or consonant from the same class. Match Levenshtein distance, edit type counts, and edit offsets. Keep the first form the analyzer rejects and the target prose lacks as an exact token.",
            "alignment_tie_break": "On equal-cost backtracking paths, choose match or substitution before deletion, then insertion.",
            "offset_convention": "Offsets refer to positions in the NFC and casefolded original title, beginning at 0.",
            "seed": SEED,
            "max_control_attempts_per_item": CONTROL_ATTEMPTS,
            "letter_choices": {"vowels": VOWELS, "consonants": CONSONANTS},
            "dependencies": expanded["methods"]["dependencies"],
            "wheel_sha256": expanded["methods"]["wheel_sha256"],
            "prose_and_tokenization": {
                field: expanded["methods"][field] for field in (
                    "prose", "exact_overlap", "excluded_sections", "excluded_tag_names", "excluded_link_namespaces", "token_pattern"
                )
            },
            "interpretation": "This fixture controls the query changes for a fixed article. Analyzer rejection is the operational definition of a nonword here. Search scores, tokenizer effects and behavior on broader title types require separate evaluation.",
        },
        "items": items,
    }
    with Path(argv[1]).open("x", encoding="utf-8") as output:
        json.dump(fixture, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(selection))
    print(json.dumps([
        [item["queries"][key]["word"] for key in ("exact_title", "finnish_inflection", "matched_nonword")]
        for item in items[:8]
    ], ensure_ascii=False))


if __name__ == "__main__":
    main()
