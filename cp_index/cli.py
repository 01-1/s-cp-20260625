from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .llm import summarize_with_pi
from .search import search_index
from .sources import read_source
from .storage import Entry, default_index_dir, load_entries, save_entry
from .summarizer import fallback_summary, render_prompt


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="cp-index",
        description="Summarize and search competitive programming solutions.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    summarize_parser = subparsers.add_parser("summarize", help="Summarize one problem.")
    summarize_parser.add_argument("solution", help="Path to the .cpp solution.")
    summarize_parser.add_argument("statement", help="Path or URL to the problem statement.")
    summarize_parser.add_argument("editorial", help="Path or URL to the editorial.")
    summarize_parser.add_argument(
        "--title",
        help="Problem title. Defaults to the solution filename stem.",
    )
    summarize_parser.add_argument(
        "--index-dir",
        type=Path,
        default=default_index_dir(),
        help="Directory where summaries are stored.",
    )
    summarize_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the generated prompt instead of calling an LLM.",
    )
    summarize_parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Use a simple local fallback summary.",
    )

    search_parser = subparsers.add_parser("search", help="Search saved summaries.")
    search_parser.add_argument("query", help="Search text, for example: 'offline dsu'.")
    search_parser.add_argument(
        "--index-dir",
        type=Path,
        default=default_index_dir(),
        help="Directory where summaries are stored.",
    )
    search_parser.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()

    if args.command == "summarize":
        return summarize_command(args)
    if args.command == "search":
        return search_command(args)
    return 1


def summarize_command(args: argparse.Namespace) -> int:
    solution_source = read_source(args.solution)
    statement_source = read_source(args.statement)
    editorial_source = read_source(args.editorial)
    title = args.title or Path(args.solution).stem

    prompt = render_prompt(
        title=title,
        solution_cpp=solution_source.text,
        problem_statement=statement_source.text,
        editorial=editorial_source.text,
    )

    if args.dry_run:
        print(prompt)
        return 0

    if args.no_llm:
        summary = fallback_summary(
            title,
            solution_source.text,
            statement_source.text,
            editorial_source.text,
        )
    else:
        summary = summarize_with_pi(prompt)

    entry = Entry.from_summary(
        title=title,
        sources=[solution_source.label, statement_source.label, editorial_source.label],
        summary_markdown=summary,
    )
    save_entry(args.index_dir, entry)
    print(f"Saved {entry.slug}")
    print(args.index_dir / entry.slug / "summary.md")
    return 0


def search_command(args: argparse.Namespace) -> int:
    entries = load_entries(args.index_dir)
    results = search_index(entries, args.query, limit=args.limit)

    if not results:
        print("No matches.")
        return 0

    for score, entry in results:
        metadata = json.dumps(entry.metadata, sort_keys=True)
        print(f"{score:0.2f}  {entry.title}")
        print(f"      {entry.path}")
        print(f"      {metadata}")
    return 0
