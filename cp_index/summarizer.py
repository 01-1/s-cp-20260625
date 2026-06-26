from __future__ import annotations


def render_prompt(
    title: str,
    solution_cpp: str,
    problem_statement: str,
    editorial: str,
) -> str:
    return f"""Create a searchable competitive programming summary.

Problem title: {title}

Return Markdown with exactly these sections:

# {title}

## Core Idea
2-4 sentences.

## Tags
- tag

## Patterns
- reusable pattern

## Key Observation
Explain the insight that unlocks the problem.

## Algorithm
Concise numbered steps.

## Complexity
Time and memory complexity.

## Implementation Notes
Important details from the C++ solution.

## Pitfalls
Common wrong turns or edge cases.

## Search Keywords
- keyword

Prefer precise searchable language over motivational explanation.

<problem_statement>
{problem_statement}
</problem_statement>

<editorial>
{editorial}
</editorial>

<solution_cpp>
{solution_cpp}
</solution_cpp>
"""


def fallback_summary(
    title: str,
    solution_cpp: str,
    problem_statement: str,
    editorial: str,
) -> str:
    tags = infer_tags(" ".join([solution_cpp, problem_statement, editorial]))
    tag_lines = "\n".join(f"- {tag}" for tag in tags) or "- unknown"
    return f"""# {title}

## Core Idea
Local fallback summary was used because `--no-llm` was passed. Re-run without `--no-llm` to generate a real semantic summary with Pi.

## Tags
{tag_lines}

## Patterns
- extracted-from-source

## Key Observation
Needs LLM summarization.

## Algorithm
1. Read the statement, editorial, and C++ solution.
2. Generate a searchable summary from the combined context.

## Complexity
Needs LLM summarization.

## Implementation Notes
The solution has {len(solution_cpp.splitlines())} lines of C++.

## Pitfalls
Needs LLM summarization.

## Search Keywords
{tag_lines}
"""


def infer_tags(text: str) -> list[str]:
    lowered = text.lower()
    checks = {
        "dp": ["dp", "dynamic programming"],
        "graphs": ["graph", "dfs", "bfs", "dijkstra", "tree"],
        "dsu": ["dsu", "union", "find_set", "disjoint"],
        "binary-search": ["binary search", "lower_bound", "upper_bound"],
        "greedy": ["greedy", "sort"],
        "number-theory": ["mod", "gcd", "prime"],
        "strings": ["string", "prefix", "suffix", "kmp", "z-function"],
    }
    return [tag for tag, needles in checks.items() if any(needle in lowered for needle in needles)]
