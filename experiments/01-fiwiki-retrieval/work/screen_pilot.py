from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys

from pyomorfi import load_omorfi

from extract_pilot_prose import (
    SKIP_NAMESPACES, SKIP_SECTIONS, SKIP_TAGS, TOKEN_PATTERN, folded, tokens,
)
from sample_pilot import DOWNLOADS, PROJECT, WORK

NOMINAL_POS = {"ADJ", "NOUN", "PROPN"}
OMIT_QUALIFIER = re.compile(r"\s+\([^()]+\)\s*$")
analyzer = load_omorfi()


@dataclass(frozen=True, order=True)
class NominalReading:
    lemma: str
    pos: str
    case: str
    number: str

    @property
    def lexeme(self) -> tuple[str, str]:
        return self.lemma, self.pos

    @property
    def inflection(self) -> tuple[str, str]:
        return self.case, self.number

    def as_evidence(self) -> dict:
        return {"lemma": self.lemma, "pos": self.pos, "case": self.case, "number": self.number}


@cache
def nominal_readings(word: str) -> tuple[NominalReading, ...]:
    if len(word) < 2 or not word.isalpha():
        return ()
    readings = set()
    for analysis in analyzer.analyse(word):
        if (
            analysis.upos not in NOMINAL_POS
            or len(analysis.lemmas) != 1
            or "[GUESS=" in analysis.raw
            or analysis.misc.get("Derivation")
            or analysis.ufeats.get("Style")
        ):
            continue
        case = analysis.ufeats.get("Case")
        number = analysis.ufeats.get("Number")
        if case and number:
            readings.add(NominalReading(folded(analysis.lemmas[0]), analysis.upos, case, number))
    return tuple(sorted(readings))


def match_inflection(title_form: str, body_form: str) -> list[dict]:
    if folded(title_form) == folded(body_form):
        return []
    title_readings = nominal_readings(title_form)
    if not title_readings:
        return []
    body_readings = nominal_readings(body_form)
    title_lexemes = {reading.lexeme for reading in title_readings}
    body_lexemes = {reading.lexeme for reading in body_readings}
    matches = []
    for origin in title_readings:
        for target in body_readings:
            if origin.lexeme == target.lexeme and origin.inflection != target.inflection:
                matches.append({
                    "body_form": body_form,
                    "title_analysis": origin.as_evidence(),
                    "body_analysis": target.as_evidence(),
                    "ambiguous_lexeme": len(title_lexemes) != 1 or len(body_lexemes) != 1,
                })
    return matches


def screen(article: dict) -> dict:
    title = article["title"]
    title_without_qualifier = OMIT_QUALIFIER.sub("", title)
    base_forms = {folded(token) for token in tokens(title_without_qualifier)}
    missing = set(article["missing_title_tokens"])
    missing_forms = {folded(t): t for t in article["title_tokens"] if folded(t) in missing}
    missing_word_evidence = []
    if missing:
        body_forms = sorted({word for text in article["prose"] for word in tokens(text)}, key=lambda word: (folded(word), word))
        for canonical, title_form in missing_forms.items():
            matches = [
                evidence for body_form in body_forms
                for evidence in match_inflection(title_form, body_form)
            ]
            missing_word_evidence.append({
                "title_form": title_form,
                "normalized": canonical,
                "in_trailing_qualifier_only": canonical not in base_forms,
                "analyzer_matches": matches,
            })

    scoped_matches = [
        match
        for word in missing_word_evidence if not word["in_trailing_qualifier_only"]
        for match in word["analyzer_matches"]
    ]
    return {
        **{key: value for key, value in article.items() if key != "prose"},
        "all_tokens_present_excluding_trailing_qualifier": bool(base_forms) and not (base_forms & missing),
        "missing_word_evidence": missing_word_evidence,
        "has_unambiguous_inflection_outside_qualifier": any(not match["ambiguous_lexeme"] for match in scoped_matches),
        "has_ambiguous_inflection_outside_qualifier": any(match["ambiguous_lexeme"] for match in scoped_matches),
    }


def main() -> None:
    if not match_inflection("talo", "talossa") or match_inflection("talo", "talo"):
        raise ValueError("Finnish analyzer smoke test failed")
    if nominal_readings("NeveraWordxyz"):
        raise ValueError("Unknown analyzer guesses must stay out of the pilot screen")

    source = WORK / "fiwiki-20261201-pilot-prose.jsonl"
    articles = [screen(json.loads(line)) for line in source.read_text(encoding="utf-8").splitlines()]
    summary = {
        "articles": len(articles),
        "all_title_tokens_present": sum(a["all_title_tokens_present"] for a in articles),
        "title_phrase_present": sum(a["title_phrase_present"] for a in articles),
        "all_title_tokens_present_excluding_trailing_qualifier": sum(a["all_tokens_present_excluding_trailing_qualifier"] for a in articles),
        "missing_only_trailing_qualifier_tokens": sum(
            bool(a["missing_title_tokens"]) and a["all_tokens_present_excluding_trailing_qualifier"]
            for a in articles
        ),
        "unambiguous_inflection_candidate_articles_outside_qualifier": sum(
            a["has_unambiguous_inflection_outside_qualifier"] for a in articles
        ),
        "ambiguous_inflection_candidate_articles_outside_qualifier": sum(
            a["has_ambiguous_inflection_outside_qualifier"] for a in articles
        ),
        "articles_with_any_inflection_candidate_in_full_title": sum(
            any(word["analyzer_matches"] for word in a["missing_word_evidence"])
            for a in articles
        ),
    }
    if summary["articles"] != 40 or summary["title_phrase_present"] > summary["all_title_tokens_present"]:
        raise ValueError("Pilot summary is inconsistent")
    for article in articles:
        if bool(article["missing_title_tokens"]) == article["all_title_tokens_present"]:
            raise ValueError(f"Inconsistent title overlap for {article['page_id']}")

    report = {
        "purpose": "Pilot screening for Finnish Wikipedia self-retrieval",
        "snapshot": "fiwiki-20261201",
        "pilot_manifest": "fiwiki-20261201-pilot-manifest.json",
        "input_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (PROJECT / "fiwiki-20261201-pilot-manifest.json", source)
        },
        "methods": {
            "status": "Provisional eligibility checks ahead of retrieval scoring",
            "prose": "Keep lead and remaining body paragraphs. Remove headings, reference and related-link sections, templates, notes, tables, lists, file and category links, and bare URLs. Keep ordinary wikilink display text and adjacent suffixes.",
            "exact_overlap": "Unicode NFC, casefolded comparison of all letter/number title tokens against body tokens. Internal hyphens and apostrophes remain part of a token. A complete phrase must be contiguous within a single paragraph.",
            "excluded_sections": sorted(SKIP_SECTIONS),
            "excluded_tag_names": sorted(SKIP_TAGS),
            "excluded_link_namespaces": sorted(SKIP_NAMESPACES),
            "token_pattern": TOKEN_PATTERN.pattern,
            "qualifier": "A secondary check drops one terminal parenthetical title qualifier. The primary full-title result retains all tokens.",
            "qualifier_pattern": OMIT_QUALIFIER.pattern,
            "inflection": "For an absent alphabetic title form of at least two characters, look for a different body form with a shared lexical lemma and part of speech and a distinct case or number. The pilot includes noun, proper-noun and adjective readings with case and number. Guessed, derivational, stylistically marked and multi-lemma readings are excluded. A match is marked ambiguous if either form supports multiple remaining lemma and part-of-speech combinations.",
            "dependencies": {name: importlib.metadata.version(name) for name in (
                "mwparserfromhell", "pyomorfi", "kfst", "immutables",
            )},
            "wheel_sha256": {
                wheel.name: hashlib.sha256(wheel.read_bytes()).hexdigest()
                for directory in ("parser-wheel", "morphology-wheels")
                for wheel in sorted((DOWNLOADS / directory).glob("*.whl"))
            },
            "limitations": "The analyzer provides lexical possibilities for isolated tokens. Contextual interpretation, matched non-morphological controls and retrieval scores require separate checks.",
        },
        "summary": summary,
        "articles": articles,
    }
    with Path(sys.argv[1]).open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")

    print(json.dumps(summary))
    for article in articles:
        if article["missing_word_evidence"]:
            evidence = [
                [word["title_form"], word["in_trailing_qualifier_only"],
                 [[m["body_form"], m["body_analysis"]["lemma"], m["ambiguous_lexeme"]] for m in word["analyzer_matches"]]]
                for word in article["missing_word_evidence"]
            ]
            print(json.dumps([article["title"], evidence], ensure_ascii=False))


if __name__ == "__main__":
    main()
