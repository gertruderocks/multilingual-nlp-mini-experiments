"""Extract the article text from a fixed set of Finnish LibreOffice Calc help pages."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


BASE_URL = "https://help.libreoffice.org/26.2/fi/text/scalc/guide/"
SKIP_CLASSES = {"relatedtopics", "samplefilesection", "xapian-omega-search"}
SKIP_TAGS = {"noscript", "script", "style"}
BLOCK_TAGS = {"br", "dd", "dt", "h2", "h3", "h4", "li", "p", "pre", "table", "td", "th", "tr"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "param", "source", "track", "wbr"}


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.title = []
        self.body = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        blocks_text = (
            tag in SKIP_TAGS
            or ("hidden" in attrs and not attrs.get("id", "").startswith("default"))
            or bool(SKIP_CLASSES.intersection(attrs.get("class", "").split()))
        )
        if tag not in VOID_TAGS:
            self.stack.append((tag, attrs.get("id"), blocks_text))
        if tag in BLOCK_TAGS and self.in_body:
            self.body.append("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS and self.in_body:
            self.body.append("\n")
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                # Some generated pages include invalid HTML. An unmatched end tag
                # inside an article cannot close the article's container.
                del self.stack[index:]
                break

    @property
    def in_body(self):
        return (
            any(element_id == "DisplayArea" for _, element_id, _ in self.stack)
            and not any(skip for _, _, skip in self.stack)
        )

    def handle_data(self, data):
        if self.in_body:
            if any(tag == "h1" for tag, _, _ in self.stack):
                self.title.append(data)
            else:
                self.body.append(data)

    def get_article(self):
        title = " ".join("".join(self.title).split())
        lines = (" ".join(line.split()) for line in "".join(self.body).splitlines())
        body = "\n".join(line for line in lines if line)
        if not title or not body:
            raise ValueError("Expected a help article with a title and body")
        return title, body


def fetch_document(record, html_dir):
    page_id = record["id"]
    if not re.fullmatch(r"[a-z0-9_]+", page_id):
        raise ValueError(f"Invalid Calc help page ID: {page_id!r}")
    url = BASE_URL + page_id + ".html"
    if "url" in record and record["url"] != url:
        raise ValueError(f"Unexpected help URL for {page_id}: {record['url']}")
    cache_path = html_dir / f"{page_id}.html" if html_dir else None
    if cache_path and cache_path.is_file():
        raw = cache_path.read_bytes()
    else:
        request = Request(url, headers={"User-Agent": "Finnish Docs Search Evaluation/1.0"})
        with urlopen(request, timeout=20) as response:
            if response.geturl() != url:
                raise ValueError(f"Unexpected redirect for {url}: {response.geturl()}")
            raw = response.read()
        if cache_path:
            cache_path.write_bytes(raw)

    raw_sha256 = hashlib.sha256(raw).hexdigest()
    if record["raw_sha256"] != raw_sha256:
        raise ValueError(f"Source HTML checksum changed for {page_id}")
    parser = ArticleParser()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    title, body = parser.get_article()
    if record["title"] != title:
        raise ValueError(f"Indexed title changed for {page_id}: {title}")
    return {"id": page_id, "title": title, "url": url, "raw_sha256": raw_sha256, "text": body}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Path to the JSON source manifest")
    parser.add_argument("output", type=Path, help="Where to write the extracted JSON corpus")
    parser.add_argument("--html-dir", type=Path, help="Optional cache of source HTML files")
    args = parser.parse_args()

    if args.html_dir:
        args.html_dir.mkdir(parents=True, exist_ok=True)
    records = sorted(json.loads(args.manifest.read_text(encoding="utf-8")), key=lambda item: item["id"])
    with ThreadPoolExecutor(max_workers=5) as workers:
        corpus = list(workers.map(lambda record: fetch_document(record, args.html_dir), records))
    args.output.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(corpus)} help articles to {args.output}")


if __name__ == "__main__":
    main()
