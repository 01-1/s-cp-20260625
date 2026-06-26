from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass
class Entry:
    title: str
    slug: str
    path: Path
    summary_markdown: str
    metadata: dict[str, object]

    @classmethod
    def from_summary(
        cls,
        title: str,
        sources: list[str],
        summary_markdown: str,
    ) -> "Entry":
        slug = slugify(title)
        metadata = {
            "title": title,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "sources": sources,
            "tags": extract_list(summary_markdown, "Tags"),
            "keywords": extract_list(summary_markdown, "Search Keywords"),
            "patterns": extract_list(summary_markdown, "Patterns"),
        }
        return cls(
            title=title,
            slug=slug,
            path=Path(slug),
            summary_markdown=summary_markdown,
            metadata=metadata,
        )

    def search_text(self) -> str:
        return "\n".join(
            [
                self.title,
                self.summary_markdown,
                json.dumps(self.metadata, sort_keys=True),
            ]
        )


def default_index_dir() -> Path:
    return Path("cp_index_data")


def save_entry(index_dir: Path, entry: Entry) -> None:
    entry_dir = index_dir / entry.slug
    entry_dir.mkdir(parents=True, exist_ok=True)
    (entry_dir / "summary.md").write_text(entry.summary_markdown, encoding="utf-8")
    (entry_dir / "metadata.json").write_text(
        json.dumps(entry.metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def load_entries(index_dir: Path) -> list[Entry]:
    if not index_dir.exists():
        return []

    entries: list[Entry] = []
    for metadata_path in sorted(index_dir.glob("*/metadata.json")):
        summary_path = metadata_path.parent / "summary.md"
        if not summary_path.exists():
            continue
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        entries.append(
            Entry(
                title=str(metadata.get("title", metadata_path.parent.name)),
                slug=metadata_path.parent.name,
                path=summary_path,
                summary_markdown=summary_path.read_text(encoding="utf-8"),
                metadata=metadata,
            )
        )
    return entries


def slugify(text: str) -> str:
    slug = SLUG_RE.sub("-", text.lower()).strip("-")
    return slug or "untitled"


def extract_list(markdown: str, heading: str) -> list[str]:
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if line.strip().lower() == f"## {heading}".lower():
            return parse_list_block(lines[index + 1 :])
    return []


def parse_list_block(lines: list[str]) -> list[str]:
    values: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            break
        if stripped.startswith("- "):
            values.append(stripped[2:].strip())
        elif stripped and not values:
            values.extend(part.strip() for part in stripped.split(",") if part.strip())
    return values
