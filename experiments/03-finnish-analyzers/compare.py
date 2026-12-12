"""Compare whole-word candidates from the pinned Finnish analyzers."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from importlib.resources import files
import json
from pathlib import Path
import unicodedata

import pyvoikko

from make_query_triplets import recognized_analyses
from select_queries import (
    CASES, FOLLOWUP, ORIGINAL, PER_CASE, PROJECT, file_hash, folded, read_json, write_json,
)

FIXTURE = PROJECT / "fresh-queries.json"
ORIGINAL_SCORES = ORIGINAL.parent / "retrieval" / "fiwiki-20261201-retrieval-results.json"
VERSIONS = {"pyomorfi": "1.0.1", "pyvoikko": "0.6", "kfst": "4.3.3", "immutables": "0.21"}
MODELS = {
    "pyomorfi": (
        "omorfi.describe.kfst",
        "752013cc5e67d49befe1206f5e93890d8f8bd0ed653dbfff5a7c325776d8cc02",
    ),
    "pyvoikko": (
        "voikko.kfst",
        "54a755be0b08aa2324b8a6ab6dd1d2877d62659d193a8e36f9ce207211875b28",
    ),
}


def model_provenance() -> dict:
    for package, expected in VERSIONS.items():
        if version(package) != expected:
            raise ValueError(f"Expected {package} {expected}, found {version(package)}")
    models = {}
    for package, (name, expected) in MODELS.items():
        digest = sha256(files(package).joinpath(name).read_bytes()).hexdigest()
        if digest != expected:
            raise ValueError(f"Unexpected model bytes for {name}")
        models[package] = {"file": name, "sha256": digest}
    return {"packages": VERSIONS, "models": models}


def whole_word(lemma: str) -> str | None:
    candidate = folded(lemma)
    return candidate if candidate.isalpha() else None


def omorfi_readings(word: str) -> list[dict]:
    readings = []
    for analysis in recognized_analyses(word):
        if len(analysis.lemmas) != 1:
            candidate, exclusion = None, "multiple_lemmas"
        elif (analysis.misc or {}).get("Derivation") or (analysis.ufeats or {}).get("Style"):
            candidate, exclusion = None, "derivation_or_style"
        else:
            candidate = whole_word(analysis.lemmas[0])
            exclusion = None if candidate else "no_alphabetic_form"
        readings.append({
            "lemmas": analysis.lemmas, "pos": analysis.upos,
            "raw": analysis.raw, "candidate": candidate, "exclusion": exclusion,
        })
    return readings


def voikko_readings(spellings: tuple[str, ...]) -> list[dict]:
    readings = {}
    for spelling in spellings:
        for analysis in pyvoikko.analyse(spelling):
            parts = [part.BASEFORM for part in (analysis.COMPOUND_PARTS or ())]
            if parts:
                candidate, exclusion = None, "compound_split"
            else:
                candidate = whole_word(analysis.BASEFORM or "")
                exclusion = None if candidate else "no_alphabetic_form"
            readings.setdefault((analysis.FSTOUTPUT, analysis.BASEFORM), {
                "baseform": analysis.BASEFORM, "class": analysis.CLASS,
                "parts": parts, "raw": analysis.FSTOUTPUT,
                "candidate": candidate, "exclusion": exclusion,
            })
    return list(readings.values())


def set_relation(voikko: set[str], omorfi: set[str]) -> str:
    if voikko == omorfi:
        return "identical_nonempty" if voikko else "both_empty"
    if not voikko or not omorfi:
        return "one_empty"
    return "overlapping" if voikko & omorfi else "disjoint"


def compare(item: dict) -> dict:
    word = unicodedata.normalize("NFC", item["word"])
    spellings = tuple(dict.fromkeys((word, folded(word))))
    reference = folded(item["lemma"])
    readings = {"voikko": voikko_readings(spellings), "omorfi": omorfi_readings(word)}
    sets = {
        tool: {row["candidate"] for row in analysis if row["candidate"]}
        for tool, analysis in readings.items()
    }
    has_reference = tuple(reference in sets[tool] for tool in ("voikko", "omorfi"))
    coverage = {
        (True, True): "both", (True, False): "voikko_only",
        (False, True): "omorfi_only", (False, False): "neither",
    }[has_reference]
    return {
        **item, "input_spellings": list(spellings), "reference_lemma": reference,
        "coverage": coverage, "set_relation": set_relation(sets["voikko"], sets["omorfi"]),
        **{
            tool: {"candidates": sorted(candidates), "recognized_readings": readings[tool]}
            for tool, candidates in sets.items()
        },
    }


def diagnostic_queries() -> list[dict]:
    queries = {row["page_id"]: row for row in read_json(ORIGINAL)["items"]}
    cases = []
    for old in read_json(ORIGINAL_SCORES)["results"]:
        score = old["queries"]["finnish_inflection"]
        if score["lemmatized_bm25"]["target_rank_worst"] is not None:
            continue
        item = queries[old["page_id"]]
        original = item["queries"]["finnish_inflection"]
        if score["word"] != original["word"]:
            raise ValueError("The baseline and the query fixture disagree on the diagnostic word")
        cases.append({
            "word": original["word"], "lemma": original["lemma"], "case": "Ine",
            "attestation": original["reference_evidence"],
            "experiment_01_target": item["title"],
            "experiment_01_fallback": score["normalization_status"],
        })
    if Counter(row["experiment_01_fallback"] for row in cases) != {
        "ambiguous_lemma": 4, "multiple_lemmas_in_reading": 4,
    }:
        raise ValueError("The eight original diagnostic cases did not match the published split")
    return cases


def summarize(rows: list[dict]) -> dict:
    return {
        "queries": len(rows),
        "coverage": dict(sorted(Counter(row["coverage"] for row in rows).items())),
        "set_relation": dict(sorted(Counter(row["set_relation"] for row in rows).items())),
        "by_analyzer": {
            tool: {
                "zero_candidates": sum(not row[tool]["candidates"] for row in rows),
                "one_candidate": sum(len(row[tool]["candidates"]) == 1 for row in rows),
                "multiple_candidates": sum(len(row[tool]["candidates"]) > 1 for row in rows),
            }
            for tool in ("voikko", "omorfi")
        },
    }


def audit_voikko_split_baseforms(rows: list[dict]) -> dict:
    """Describe the full base forms Voikko returned inside excluded split readings."""
    excluded_reference_rows = [
        row for row in rows
        if row["reference_lemma"] not in row["voikko"]["candidates"]
        and any(
            reading["exclusion"] == "compound_split"
            and whole_word(reading["baseform"] or "") == row["reference_lemma"]
            for reading in row["voikko"]["recognized_readings"]
        )
    ]
    voikko_coverage = sum(row["reference_lemma"] in row["voikko"]["candidates"] for row in rows)
    return {
        "status": "post_run_diagnostic",
        "queries": len(rows),
        "voikko_primary_coverage": voikko_coverage,
        "attested_voikko_baseform_in_excluded_split": len(excluded_reference_rows),
        "among_omorfi_only": sum(row["coverage"] == "omorfi_only" for row in excluded_reference_rows),
        "voikko_coverage_if_split_baseforms_retained": voikko_coverage + len(excluded_reference_rows),
    }


def validated_items() -> list[dict]:
    fixture = read_json(FIXTURE)
    if fixture["prior_fixture_sha256"] != {
        ORIGINAL.name: file_hash(ORIGINAL),
        "experiment-02/fresh-queries.json": file_hash(FOLLOWUP),
    }:
        raise ValueError("An input query fixture changed after selection")
    items = fixture["items"]
    if Counter(item["case"] for item in items) != {case: PER_CASE for case in CASES}:
        raise ValueError("The fresh set does not meet the per-case quotas")
    for field in ("word", "lemma"):
        if len({folded(item[field]) for item in items}) != len(items):
            raise ValueError(f"The fresh set repeats a {field}")
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    provenance = model_provenance()
    fresh = [compare(item) for item in validated_items()]
    diagnostics = [compare(item) for item in diagnostic_queries()]
    report = {
        "analyzers": provenance,
        "fresh_fixture_sha256": file_hash(FIXTURE),
        "experiment_01_results_sha256": file_hash(ORIGINAL_SCORES),
        "summary": {
            "fresh": summarize(fresh),
            "fresh_by_case": {
                case: summarize([row for row in fresh if row["case"] == case]) for case in CASES
            },
            "original_misses": summarize(diagnostics),
        },
        "voikko_split_baseform_audit": audit_voikko_split_baseforms(fresh),
        "fresh": fresh,
        "original_misses": diagnostics,
    }
    write_json(args.output, report)
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
