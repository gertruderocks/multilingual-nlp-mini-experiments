from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import unicodedata

from extract_pilot_prose import folded

SEED = "20261201"
CONTROL_ATTEMPTS = 128
VOWELS = "aeiouyäö"
CONSONANTS = "bcdfghjklmnprstvwz"


@dataclass(frozen=True)
class Edit:
    operation: str
    before: str
    after: str


def align(source: str, target: str) -> list[Edit]:
    """Build one optimal character alignment with a fixed tie-break order."""
    matrix = [[0] * (len(target) + 1) for _ in range(len(source) + 1)]
    for i in range(len(source) + 1):
        matrix[i][0] = i
    for j in range(len(target) + 1):
        matrix[0][j] = j
    for i, before in enumerate(source, 1):
        for j, after in enumerate(target, 1):
            matrix[i][j] = min(
                matrix[i - 1][j - 1] + (before != after),
                matrix[i - 1][j] + 1,
                matrix[i][j - 1] + 1,
            )

    edits = []
    i, j = len(source), len(target)
    while i or j:
        if i and j:
            before, after = source[i - 1], target[j - 1]
            cost = int(before != after)
            if matrix[i][j] == matrix[i - 1][j - 1] + cost:
                edits.append(Edit("substitute" if cost else "keep", before, after))
                i -= 1
                j -= 1
                continue
        if i and matrix[i][j] == matrix[i - 1][j] + 1:
            edits.append(Edit("delete", source[i - 1], ""))
            i -= 1
        else:
            edits.append(Edit("insert", "", target[j - 1]))
            j -= 1
    return list(reversed(edits))


def operation_counts(edits: list[Edit]) -> dict[str, int]:
    counts = Counter(edit.operation for edit in edits)
    return {kind: counts[kind] for kind in ("insert", "delete", "substitute")}


def edit_positions(edits: list[Edit]) -> tuple[tuple[int, str], ...]:
    position = 0
    modifications = []
    for edit in edits:
        if edit.operation != "keep":
            modifications.append((position, edit.operation))
        position += bool(edit.before)
    return tuple(modifications)


def display_case(word: str, title: str) -> str:
    return word[:1].upper() + word[1:] if title[0].isupper() else word


def edited_letter(edit: Edit, page_id: int, attempt: int, position: int) -> str:
    base = unicodedata.normalize("NFD", edit.after)[0]
    alphabet = VOWELS if edit.after in VOWELS or base in VOWELS else CONSONANTS
    choices = [letter for letter in alphabet if letter not in (edit.before, edit.after)]
    digest = hashlib.sha256(f"{SEED}:{page_id}:{attempt}:{position}".encode("ascii")).digest()
    return choices[int.from_bytes(digest[:8], "big") % len(choices)]


def apply_control(edits: list[Edit], page_id: int, attempt: int) -> str:
    chars = []
    for position, edit in enumerate(edits):
        if edit.operation in {"insert", "substitute"}:
            chars.append(edited_letter(edit, page_id, attempt, position))
        else:
            chars.append(edit.after)
    return "".join(chars)


def matched_nonword(
    title: str,
    inflected: str,
    page_id: int,
    body_tokens: Counter,
    is_recognized: Callable[[str], bool],
) -> dict | None:
    base, target = folded(title), folded(inflected)
    edits = align(base, target)
    counts = operation_counts(edits)
    positions = edit_positions(edits)
    tried = {base, target}
    for attempt in range(CONTROL_ATTEMPTS):
        candidate = apply_control(edits, page_id, attempt)
        if candidate in tried:
            continue
        tried.add(candidate)
        control_edits = align(base, candidate)
        if (operation_counts(control_edits) != counts
                or edit_positions(control_edits) != positions
                or body_tokens[candidate]
                or is_recognized(display_case(candidate, title))):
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
