from __future__ import annotations

import bz2
import hashlib
import json
from pathlib import Path
from sys import argv

from extract_pilot_prose import extract_record, verify_markup_rules
from sample_pilot import DUMP_NAME, INDEX_NAME, PROJECT, SOURCE, read_dump_member, verify_snapshot
from screen_additional_articles import fingerprint

EXPANSION = PROJECT / "fiwiki-20261201-expanded-screen.json"
TRIPLETS = PROJECT / "fiwiki-20261201-query-triplets.json"


def main() -> None:
    expanded = json.loads(EXPANSION.read_text(encoding="utf-8"))
    triplets = json.loads(TRIPLETS.read_text(encoding="utf-8"))
    if triplets["inputs"][EXPANSION.name] != fingerprint(EXPANSION):
        raise ValueError("Triplets and expanded screen use different source files")
    verify_snapshot()
    verify_markup_rules()
    target_hashes = {
        (row["page_id"], row["revision_id"]): row["body_sha256"]
        for row in triplets["items"]
    }

    dump_path = SOURCE / DUMP_NAME
    with bz2.open(SOURCE / INDEX_NAME, "rb") as index:
        offsets = sorted({int(line.split(b":", 1)[0]) for line in index})
    boundaries = dict(zip(offsets, offsets[1:] + [dump_path.stat().st_size], strict=True))
    corpus = []
    verified_targets = set()
    rows = expanded["articles"]
    with dump_path.open("rb") as archive:
        for pos, row in enumerate(rows, 1):
            page_id = row["page_id"]
            offset = row["multistream_offset_bytes"]
            page = read_dump_member(archive, offset, boundaries[offset])[page_id]
            revision_id = int(page.findtext("revision/id", ""))
            if page.findtext("title") != row["title"] or revision_id != row["revision_id"]:
                raise ValueError(f"Pinned article mismatch: {page_id}")
            item = extract_record({"title": row["title"], "wikitext": page.findtext("revision/text", "")})
            if item["prose_token_count"] != row["prose_token_count"]:
                raise ValueError(f"Screened and rebuilt prose lengths differ: {page_id}")
            if item["prose"]:
                prose = "\n\n".join(item["prose"])
                sha256 = hashlib.sha256(prose.encode("utf-8")).hexdigest()
                key = page_id, revision_id
                if key in target_hashes:
                    if sha256 != target_hashes[key]:
                        raise ValueError(f"Pinned query target body changed: {page_id}")
                    verified_targets.add(key)
                corpus.append({
                    "page_id": page_id,
                    "revision_id": revision_id,
                    "body_sha256": sha256,
                    "prose": prose,
                })
            if pos % 125 == 0:
                print(f"Rebuilt {pos} of {len(rows)} article records.", flush=True)

    if len(corpus) != expanded["summary"]["with_extracted_prose"]:
        raise ValueError("Nonempty corpus count differs from the screen")
    if len({row["page_id"] for row in corpus}) != len(corpus):
        raise ValueError("Corpus includes duplicate page IDs")
    if verified_targets != target_hashes.keys():
        raise ValueError("One or more query targets are missing from the corpus")
    output = Path(argv[1])
    with output.open("x", encoding="utf-8") as stream:
        for doc in corpus:
            stream.write(json.dumps(doc, ensure_ascii=False) + "\n")
    print(f"Rebuilt {len(corpus)} nonempty article bodies and verified the {len(verified_targets)} target hashes.")


if __name__ == "__main__":
    main()
