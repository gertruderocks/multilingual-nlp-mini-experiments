"""Reconstruct the pinned Russian LibreOffice Calc Help 26.2 corpus."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


BASE_URL = "https://help.libreoffice.org/26.2/ru/text/scalc/guide/"
EXTRACTOR = Path(__file__).resolve().parents[1] / "04-fiwiki-tokenization-dense/fi-help-search/build_corpus.py"


def load_article_parser():
    """Reuse Study 04.1's display-area extraction and whitespace handling."""
    spec = importlib.util.spec_from_file_location("study_04_1_extractor", EXTRACTOR)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load the shared extractor at {EXTRACTOR}")
    extractor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extractor)
    return extractor.ArticleParser


def fetch_document(record, html_dir, article_parser):
    page_id = record["id"]
    if not re.fullmatch(r"[a-z0-9_]+", page_id):
        raise ValueError(f"Invalid Calc help page ID: {page_id!r}")
    url = BASE_URL + page_id + ".html"
    if record["url"] != url:
        raise ValueError(f"Unexpected source URL for {page_id}: {record['url']}")
    cache_path = html_dir / f"{page_id}.html" if html_dir else None
    cached = cache_path is not None and cache_path.is_file()
    if cached:
        raw = cache_path.read_bytes()
    else:
        request = Request(url, headers={"User-Agent": "Career Lab Russian Help Corpus/1.0"})
        with urlopen(request, timeout=30) as response:
            if response.geturl() != url:
                raise ValueError(f"Unexpected redirect for {url}: {response.geturl()}")
            raw = response.read()

    raw_sha256 = sha256(raw).hexdigest()
    if record["raw_sha256"] != raw_sha256:
        raise ValueError(f"Source HTML checksum changed for {page_id}")
    parser = article_parser()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    title, text = parser.get_article()
    if record["title"] != title or record["text_sha256"] != sha256(text.encode("utf-8")).hexdigest():
        raise ValueError(f"Extracted text or title changed for {page_id}")
    if cache_path and not cached:
        cache_path.write_bytes(raw)
    return {"id": page_id, "title": title, "url": url, "raw_sha256": raw_sha256, "text": text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Path to the frozen source manifest")
    parser.add_argument("output", type=Path, help="New JSON file for the extracted corpus")
    parser.add_argument("--html-dir", type=Path, help="Optional local cache for verified source HTML")
    args = parser.parse_args()
    if args.html_dir:
        args.html_dir.mkdir(parents=True, exist_ok=True)
    records = sorted(json.loads(args.manifest.read_text(encoding="utf-8")), key=lambda row: row["id"])
    if not records or len({row["id"] for row in records}) != len(records):
        raise ValueError("The manifest must contain distinct page IDs")
    article_parser = load_article_parser()
    with ThreadPoolExecutor(max_workers=8) as workers:
        corpus = list(workers.map(lambda row: fetch_document(row, args.html_dir, article_parser), records))
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {len(corpus)} Russian help articles to {args.output}")


if __name__ == "__main__":
    main()
