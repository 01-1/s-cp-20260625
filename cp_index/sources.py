from __future__ import annotations

import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path


URL_RE = re.compile(r"^https?://", re.IGNORECASE)


@dataclass(frozen=True)
class SourceText:
    label: str
    text: str


def read_source(value: str) -> SourceText:
    if is_url(value):
        return SourceText(label=value, text=fetch_url(value))

    path = Path(value)
    return SourceText(label=str(path), text=path.read_text(encoding="utf-8"))


def is_url(value: str) -> bool:
    return bool(URL_RE.match(value))


def fetch_url(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
            "User-Agent": "Mozilla/5.0 CP Index",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content_type = response.headers.get_content_charset() or "utf-8"
            body = response.read().decode(content_type, errors="replace")
            return html_to_text(body) if looks_like_html(body) else body
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Could not fetch {url}: HTTP {exc.code} {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not fetch {url}: {exc.reason}") from exc


def looks_like_html(text: str) -> bool:
    sample = text[:500].lower()
    return "<html" in sample or "<!doctype html" in sample or "<body" in sample


def html_to_text(html: str) -> str:
    statement = extract_codeforces_statement(html)
    if statement:
        return statement

    blog_entry = extract_codeforces_blog_entry(html)
    if blog_entry:
        return blog_entry

    parser = TextHTMLParser()
    parser.feed(html)
    return parser.text()


def extract_codeforces_statement(html: str) -> str:
    parser = CodeforcesStatementParser()
    parser.feed(html)
    return parser.text()


class CodeforcesStatementParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.capture_depth = 0
        self.inner = TextHTMLParser()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if self.capture_depth == 0 and tag == "div" and "problem-statement" in classes:
            self.capture_depth = 1
            return

        if self.capture_depth:
            self.capture_depth += 1
            self.inner.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if not self.capture_depth:
            return

        self.capture_depth -= 1
        if self.capture_depth:
            self.inner.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self.capture_depth:
            self.inner.handle_data(data)

    def text(self) -> str:
        return self.inner.text()


def extract_codeforces_blog_entry(html: str) -> str:
    parser = CodeforcesBlogEntryParser()
    parser.feed(html)
    return parser.text()


class CodeforcesBlogEntryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_topic = False
        self.topic_depth = 0
        self.capture_title = False
        self.capture_body = False
        self.body_depth = 0
        self.title_parts: list[str] = []
        self.body = TextHTMLParser()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())

        if not self.in_topic and tag == "div" and "topic" in classes:
            self.in_topic = True
            self.topic_depth = 1
            return

        if not self.in_topic:
            return

        self.topic_depth += 1

        if (
            tag == "a"
            and attrs_dict.get("href", "").startswith("/blog/entry/")
            and not self.title_parts
        ):
            self.capture_title = True
            return

        if tag == "div" and "ttypography" in classes and not self.capture_body:
            self.capture_body = True
            self.body_depth = 1
            return

        if self.capture_body:
            self.body_depth += 1
            self.body.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.capture_title and tag == "a":
            self.capture_title = False

        if self.capture_body:
            self.body_depth -= 1
            if self.body_depth == 0:
                self.capture_body = False
            else:
                self.body.handle_endtag(tag)

        if self.in_topic:
            self.topic_depth -= 1
            if self.topic_depth == 0:
                self.in_topic = False

    def handle_data(self, data: str) -> None:
        if self.capture_title:
            self.title_parts.append(data)
        elif self.capture_body:
            self.body.handle_data(data)

    def text(self) -> str:
        title = " ".join(part.strip() for part in self.title_parts if part.strip())
        body = self.body.text()
        if title and body:
            return f"{title}\n\n{body}"
        return body


class TextHTMLParser(HTMLParser):
    BLOCK_TAGS = {
        "br",
        "div",
        "h1",
        "h2",
        "h3",
        "li",
        "p",
        "pre",
        "section",
        "table",
        "tr",
    }
    SKIP_TAGS = {"script", "style"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
        elif self.skip_depth == 0 and tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
        elif self.skip_depth == 0 and tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0:
            self.parts.append(data)

    def text(self) -> str:
        raw = "".join(self.parts)
        raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
        raw = re.sub(r"\n\s*\n\s*\n+", "\n\n", raw)
        lines = [line.strip() for line in raw.splitlines()]
        return "\n".join(line for line in lines if line).strip()
