from __future__ import annotations

import bz2
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

DUMP_DATE = "20261201"
PILOT_SEED = "20261201"
SAMPLE_SIZE = 40
WORK = Path(__file__).resolve().parent
PROJECT = WORK.parent
DOWNLOADS = PROJECT / "downloads"
SOURCE = DOWNLOADS / "fiwiki" / DUMP_DATE
SOURCE_URL = f"https://dumps.wikimedia.org/fiwiki/{DUMP_DATE}"
DUMP_NAME = f"fiwiki-{DUMP_DATE}-pages-articles-multistream.xml.bz2"
INDEX_NAME = f"fiwiki-{DUMP_DATE}-pages-articles-multistream-index.txt.bz2"
SOURCE_FILES = {
    DUMP_NAME: "058723b790a0911ad14fa9a0b4c04291d2b5a47a",
    INDEX_NAME: "ea7c11a6d03b3bc74932ab034eb365ea2c457195",
}


def verify_snapshot() -> None:
    for name, expected in SOURCE_FILES.items():
        with (SOURCE / name).open("rb") as source:
            actual = hashlib.file_digest(source, "sha1").hexdigest()
        if actual != expected:
            raise ValueError(f"Snapshot checksum mismatch for {name}")


def page_rank(record: tuple[int, int]) -> tuple[bytes, int]:
    _, page_id = record
    key = f"{PILOT_SEED}:{page_id}".encode("ascii")
    return hashlib.sha256(key).digest(), page_id


def read_dump_member(archive, start: int, stop: int) -> dict[int, ElementTree.Element]:
    archive.seek(start)
    xml = bz2.decompress(archive.read(stop - start))
    first_page = xml.index(b"<page>")
    last_page_end = xml.rindex(b"</page>") + len(b"</page>")
    pages = ElementTree.fromstring(b"<pages>" + xml[first_page:last_page_end] + b"</pages>")
    return {int(page.findtext("id", "")): page for page in pages}


def select_articles() -> dict:
    with bz2.open(SOURCE / INDEX_NAME, "rb") as index:
        records = []
        for line in index:
            offset, page_id, _title = line.split(b":", 2)
            records.append((int(offset), int(page_id)))

    offsets = sorted({offset for offset, _ in records})
    with (SOURCE / DUMP_NAME).open("rb") as archive:
        stop_offsets = offsets[1:] + [(SOURCE / DUMP_NAME).stat().st_size]
        boundaries = dict(zip(offsets, stop_offsets, strict=True))
        records.sort(key=page_rank)
        selected = []
        excluded = Counter()
        examined = 0

        for offset, page_id in records:
            examined += 1
            page = read_dump_member(archive, offset, boundaries[offset])[page_id]
            if page.findtext("ns") != "0":
                excluded["outside_main_namespace"] += 1
                continue
            if page.find("redirect") is not None:
                excluded["redirect"] += 1
                continue

            revision = page.find("revision")
            if revision is None or not (revision.findtext("text") or "").strip():
                excluded["missing_or_empty_revision_text"] += 1
                continue

            revision_id = int(revision.findtext("id", ""))
            selected.append({
                "page_id": page_id,
                "title": page.findtext("title"),
                "revision_id": revision_id,
                "revision_timestamp_utc": revision.findtext("timestamp"),
                "revision_url": f"https://fi.wikipedia.org/w/index.php?oldid={revision_id}",
                "multistream_offset_bytes": offset,
            })
            if len(selected) == SAMPLE_SIZE:
                break

    if len(selected) != SAMPLE_SIZE:
        raise ValueError(f"Expected {SAMPLE_SIZE} eligible pages, selected {len(selected)}")
    if len({p["page_id"] for p in selected}) != SAMPLE_SIZE:
        raise ValueError("Repeated page ID in pilot")
    if len({p["revision_id"] for p in selected}) != SAMPLE_SIZE:
        raise ValueError("Repeated revision ID in pilot")
    if not all(p["title"] and p["revision_timestamp_utc"] for p in selected):
        raise ValueError("Missing title or revision timestamp in pilot")

    return {
        "purpose": "Candidate articles for the Finnish Wikipedia self-retrieval extraction pilot",
        "snapshot": {
            "wiki": "fiwiki",
            "dump_date": "2026-12-01",
            "files": [
                {"name": name, "url": f"{SOURCE_URL}/{name}", "sha1": sha1}
                for name, sha1 in SOURCE_FILES.items()
            ],
        },
        "sampling": {
            "seed": PILOT_SEED,
            "method": (
                "Rank all index rows by ascending SHA-256 digest of the ASCII string "
                "'20261201:<page_id>', using decimal page IDs without leading zeroes. "
                "Break ties by ascending numeric page ID. Take the first 40 pages with "
                "namespace ID 0, no XML redirect element, and nonempty revision text."
            ),
            "index_rows": len(records),
            "candidates_examined": examined,
            "excluded": dict(sorted(excluded.items())),
            "sample_size": SAMPLE_SIZE,
        },
        "articles": selected,
    }


def main() -> None:
    output = Path(sys.argv[1])
    verify_snapshot()
    manifest = select_articles()
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({
        "output": str(output.resolve()),
        "sampling": manifest["sampling"],
        "first_three_titles": [page["title"] for page in manifest["articles"][:3]],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
