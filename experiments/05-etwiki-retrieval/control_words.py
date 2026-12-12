"""Generate matched Estonian controls without using a word analyzer."""

from __future__ import annotations

from collections.abc import Collection
from hashlib import sha256
import unicodedata

from extract_pilot_prose import folded
from query_edits import Edit, align, display_case, edit_positions, operation_counts

SEED = "etwiki-exp05"
CONTROL_ATTEMPTS = 128
VOWELS = "aeiouõäöü"
CONSONANTS = "bdfghjklmnprsšzžtv"


def _replacement(edit: Edit, seed: str, page_id: int, attempt: int, position: int) -> str:
    base = unicodedata.normalize("NFD", edit.after)[0]
    alphabet = VOWELS if edit.after in VOWELS or base in VOWELS else CONSONANTS
    choices = [letter for letter in alphabet if letter not in (edit.before, edit.after)]
    key = f"{seed}:{page_id}:{attempt}:{position}".encode("utf-8")
    choice = int.from_bytes(sha256(key).digest()[:8], "big") % len(choices)
    return choices[choice]


def matched_control(
    title: str,
    inflected: str,
    page_id: int,
    lead_tokens: Collection[str],
    reference_vocabulary: Collection[str],
    *,
    seed: str = SEED,
) -> dict | None:
    """Return a control absent from the lead and reference, whose tokens are NFC casefolded."""
    base, target = folded(title), folded(inflected)
    edits = align(base, target)
    counts = operation_counts(edits)
    positions = edit_positions(edits)
    tried = {base, target}

    for attempt in range(CONTROL_ATTEMPTS):
        candidate = "".join(
            _replacement(edit, seed, page_id, attempt, position)
            if edit.operation in {"insert", "substitute"}
            else edit.after
            for position, edit in enumerate(edits)
        )
        if candidate in tried:
            continue
        tried.add(candidate)
        if candidate in lead_tokens or candidate in reference_vocabulary:
            continue
        candidate_edits = align(base, candidate)
        if operation_counts(candidate_edits) != counts or edit_positions(candidate_edits) != positions:
            continue
        return {
            "word": display_case(candidate, title),
            "edit_distance": sum(counts.values()),
            "edit_operation_counts": counts,
            "edit_operations_at_source_offsets": [
                {"source_offset": position, "operation": operation}
                for position, operation in positions
            ],
            "body_token_occurrences": 0,
            "deterministic_attempt": attempt + 1,
        }
    return None
