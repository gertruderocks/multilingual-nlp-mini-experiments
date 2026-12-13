"""Offer a Russian keyboard correction without changing the initial search."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from re import Match

from retrieve import BM25Index, TOKEN_PATTERN, folded, keyed, lexical_tokens, rank, term_evidence


POLICIES = ("zero_results", "missing_token", "guarded")
LITERAL_PREFIXES = frozenset({"код", "артикул"})


@dataclass(frozen=True)
class Suggestion:
    query: str
    original_token: str
    replacement_token: str


@dataclass(frozen=True)
class SearchView:
    query: str
    ranking: dict
    suggestion: Suggestion | None = None


class OptionalRepairSearch:
    def __init__(self, documents: list[dict], protected_tokens: Iterable[str]):
        source = keyed(documents, "id")
        self.doc_ids = sorted(source)
        self.protected = {folded(token) for token in protected_tokens}
        if any(lexical_tokens(token) != [token] for token in self.protected):
            raise ValueError("Protected terms must each be a complete lexical token")
        self.index = BM25Index()
        for position, doc_id in enumerate(self.doc_ids):
            document = source[doc_id]
            text = f"{document['title']}\n\n{document['text']}"
            self.index.add(position, lexical_tokens(text))
        self.index.finalize()

    def search(
        self, query: str, policy: str = "missing_token", *, literal_mode: bool = False
    ) -> SearchView:
        if policy not in POLICIES:
            raise ValueError(f"Unknown suggestion policy: {policy}")
        tokens = lexical_tokens(query)
        initial = SearchView(query, rank(self.index, self.doc_ids, tokens))
        if literal_mode or not tokens:
            return initial
        if policy == "zero_results" and initial.ranking["match_count"]:
            return initial
        if policy == "guarded" and tokens[0] in LITERAL_PREFIXES:
            return initial
        _, candidates = term_evidence(self.index, tokens, self.protected)
        if len(candidates) != 1:
            return initial
        candidate = candidates[0]
        original = candidate["original"]
        replacement = candidate["repair"]

        def replace_candidate(match: Match[str]) -> str:
            source = match.group()
            if source.isascii() and source.casefold() == original:
                return replacement
            return source

        # Only the eligible ASCII token changes. Preserve the other raw spans.
        proposed_query = TOKEN_PATTERN.sub(replace_candidate, query)
        expected_tokens = [replacement if token == original else token for token in tokens]
        if lexical_tokens(proposed_query) != expected_tokens:
            return initial
        return replace(initial, suggestion=Suggestion(proposed_query, original, replacement))

    def accept(self, view: SearchView) -> SearchView:
        if view.suggestion is None:
            raise ValueError("This search has no correction to accept")
        return self.search(view.suggestion.query, literal_mode=True)

    def dismiss(self, view: SearchView) -> SearchView:
        return replace(view, suggestion=None)
