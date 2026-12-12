from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unicodedata

import mwparserfromhell
from mwparserfromhell.nodes import Heading, Text
from mwparserfromhell.wikicode import Wikicode

from sample_pilot import WORK

SKIP_SECTIONS = {
    "aiheesta muualla", "external links", "huomautukset", "katso myös",
    "kirjallisuutta", "kuvia", "lähde", "lähteet", "lähteet ja viitteet",
    "references", "sources", "ulkoiset linkit", "viitteet", "viitteet ja lähteet",
}
SKIP_TAGS = {
    "gallery", "imagemap", "indicator", "mapframe", "maplink", "math",
    "ref", "references", "table", "timeline",
}
SKIP_NAMESPACES = {"category", "file", "image", "kuva", "luokka", "tiedosto"}
LIST_MARKER = "\ue000"
TOKEN_PATTERN = re.compile(r"[^\W_]+(?:[-‐‑’'][^\W_]+)*")
URL_PATTERN = re.compile(r"https?://[^\s]+", re.IGNORECASE)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def tokens(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(normalize(text))


def folded(token: str) -> str:
    return normalize(token).casefold()


def keep_body(code: Wikicode) -> Wikicode:
    nodes = []
    skip_level = None
    for node in code.nodes:
        if isinstance(node, Heading):
            if skip_level is not None and node.level <= skip_level:
                skip_level = None
            if skip_level is None:
                heading = " ".join(node.title.strip_code().casefold().split())
                if heading in SKIP_SECTIONS:
                    skip_level = node.level
                else:
                    nodes.append(Text("\n\n"))
        elif skip_level is None:
            nodes.append(node)
    return Wikicode(nodes)


def extract_prose(wikitext: str) -> list[str]:
    if LIST_MARKER in wikitext:
        raise ValueError("Reserved pilot list marker appears in the revision")
    body = keep_body(mwparserfromhell.parse(wikitext))
    for link in reversed(body.filter_wikilinks()):
        target = str(link.title).strip().lstrip(":")
        prefix, separator, _ = target.partition(":")
        if separator and prefix.strip().casefold() in SKIP_NAMESPACES:
            body.remove(link)
    for tag in reversed(body.filter_tags()):
        name = str(tag.tag).strip().casefold()
        if name in SKIP_TAGS:
            body.remove(tag)
        elif name in {"li", "dd", "dt"}:
            if tag.wiki_markup:
                body.replace(tag, LIST_MARKER)
            else:
                body.remove(tag)
        elif name == "br":
            body.replace(tag, "\n")
    text = URL_PATTERN.sub(" ", body.strip_code(normalize=True, collapse=False))
    text = "\n".join(
        "" if line.lstrip().startswith(LIST_MARKER) else line
        for line in text.splitlines()
    )
    paragraphs = (" ".join(block.split()) for block in re.split(r"\n[ \t]*\n+", text))
    return [normalize(paragraph) for paragraph in paragraphs if tokens(paragraph)]


def has_title_phrase(title: list[str], paragraphs: list[list[str]]) -> bool:
    return bool(title) and any(
        paragraph[start:start + len(title)] == title
        for paragraph in paragraphs
        for start in range(len(paragraph) - len(title) + 1)
    )


def extract_record(record: dict) -> dict:
    paragraphs = extract_prose(record["wikitext"])
    title_tokens = tokens(record["title"])
    body_token_lists = [[folded(token) for token in tokens(body)] for body in paragraphs]
    title_normalized = [folded(t) for t in title_tokens]
    vocabulary = {token for paragraph in body_token_lists for token in paragraph}
    missing = list(dict.fromkeys(t for t in title_normalized if t not in vocabulary))
    return {
        **{key: value for key, value in record.items() if key != "wikitext"},
        "prose": paragraphs,
        "prose_token_count": sum(map(len, body_token_lists)),
        "title_tokens": title_tokens,
        "missing_title_tokens": missing,
        "all_title_tokens_present": bool(title_normalized) and not missing,
        "title_phrase_present": has_title_phrase(title_normalized, body_token_lists),
    }


def verify_markup_rules() -> None:
    text = (
        "{{Infobox|Echo=TemplateWord}}\n'''Talo''' on [[koti]]. [[Talo]]ssa on ikkuna."
        "<ref>ReferenceWord</ref>\n* ListWord\n"
        "{| class=\"wikitable\"\n| TableWord\n|}\n"
        "[[Tiedosto:Photo.png|thumb|CaptionWord]][[Luokka:CategoryWord]]\n"
        "== Lähteet ==\nSectionWord\n=== Viitteet ===\nNestedWord\n"
        "== Käyttö ==\nKäyttö jatkuu.\n"
    )
    result = " ".join(extract_prose(text))
    for retained in ("Talo", "Talossa", "Käyttö jatkuu"):
        if retained not in result:
            raise AssertionError(f"Missing expected prose: {retained}")
    for removed in (
        "TemplateWord", "ReferenceWord", "ListWord", "TableWord",
        "CaptionWord", "CategoryWord", "SectionWord", "NestedWord",
    ):
        if removed in result:
            raise AssertionError(f"Unexpected markup content: {removed}")
    if has_title_phrase(["a", "b"], [["a"], ["b"]]):
        raise AssertionError("Phrase must appear inside a single paragraph")
    if folded("A\u0308ITI") != "äiti":
        raise AssertionError("Finnish diacritics must survive normalization")


def main() -> None:
    verify_markup_rules()
    source = WORK / "fiwiki-20261201-pilot-wikitext.jsonl"
    records = [extract_record(json.loads(line)) for line in source.read_text(encoding="utf-8").splitlines()]
    if len(records) != 40 or any(not article["prose"] for article in records):
        raise ValueError("Pilot must have 40 nonempty extracted article bodies")
    output = Path(sys.argv[1])
    with output.open("x", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("Extracted", len(records), "articles")
    print("Every title token present:", sum(r["all_title_tokens_present"] for r in records))
    print("Title phrase present:", sum(r["title_phrase_present"] for r in records))
    print("Missing title tokens by page ID:",
          [(r["page_id"], r["missing_title_tokens"]) for r in records if r["missing_title_tokens"]])


if __name__ == "__main__":
    main()
