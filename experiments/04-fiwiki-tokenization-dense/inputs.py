"""Load and verify the frozen inputs from the first Finnish retrieval experiment."""

from __future__ import annotations

from hashlib import sha256 as digest
import json
from pathlib import Path

from build_retrieval_corpus import BACKGROUND, FIXTURE, sha256
from sample_pilot import verify_snapshot
from score_retrieval import MANIFEST, corpus_documents

CONDITIONS = ("exact_title", "finnish_inflection", "matched_nonword")
BASELINES = ("raw_bm25", "lemmatized_bm25")
BASELINE_RESULTS = MANIFEST.with_name("fiwiki-20261201-retrieval-results.json")

INPUT_SHA256 = {
    FIXTURE.name: "c0b0239bb426eaf2dc4a7482aa2acb2a035cda4f46afffa0ae683f6a6f7dd211",
    BACKGROUND.name: "3706630f09f604c73fe6fe69fb45337beb91f6666ac0732cd13738613017c697",
    MANIFEST.name: "6017a122de3a77414907bcbbdd25b75f35ce998fa7f09f860bd742c9ae91ebca",
    BASELINE_RESULTS.name: "8609dd3f70ed925962daf93b7ec5e100fb5bf99f214e1e3babe8b085ce1ae588",
}


def read_frozen_json(path: Path) -> dict:
    data = path.read_bytes()
    if digest(data).hexdigest() != INPUT_SHA256[path.name]:
        raise ValueError(f"The frozen experiment #1 input changed: {path.name}")
    return json.loads(data)


def load_baseline() -> tuple[list[dict], dict]:
    """Return the original scored queries and the shared corpus manifest."""
    fixture = read_frozen_json(FIXTURE)
    manifest = read_frozen_json(MANIFEST)
    baseline = read_frozen_json(BASELINE_RESULTS)
    if fixture["snapshot"] != manifest["snapshot"] or baseline["snapshot"] != manifest["snapshot"]:
        raise ValueError("The original queries, corpus, and baseline must share the same snapshot")
    if baseline["input_sha256"] != {
        **manifest["input_sha256"], MANIFEST.name: INPUT_SHA256[MANIFEST.name],
    }:
        raise ValueError("The saved baseline was scored on different inputs")

    target_keys = ("page_id", "title", "revision_id", "body_sha256")
    if [tuple(item[key] for key in target_keys) for item in fixture["items"]] != [
        tuple(item[key] for key in target_keys) for item in manifest["target_pages"]
    ]:
        raise ValueError("The frozen query targets differ from the corpus targets")

    rows = baseline["results"]
    if len(rows) != 20 or len(fixture["items"]) != 20:
        raise ValueError("Expected 20 targets in the frozen queries and baseline")
    for item, row in zip(fixture["items"], rows, strict=True):
        if any(row[key] != item[key] for key in ("page_id", "title", "revision_id")):
            raise ValueError("Baseline target order or revision differs from the frozen queries")
        for condition in CONDITIONS:
            if row["queries"][condition]["word"] != item["queries"][condition]["word"]:
                raise ValueError(f"Baseline query differs for page {row['page_id']}: {condition}")
    return rows, manifest


def load_corpus(manifest: dict) -> list[tuple[int, str]]:
    """Return the original article bodies in page-ID order."""
    verify_snapshot()
    if sha256(BACKGROUND) != INPUT_SHA256[BACKGROUND.name]:
        raise ValueError("The original background article bodies changed")

    documents = sorted(corpus_documents(manifest), key=lambda document: document[0])
    if len(documents) != 576 or [page_id for page_id, _ in documents] != manifest["corpus_page_ids"]:
        raise ValueError("The extracted articles differ from the frozen corpus")
    return documents
