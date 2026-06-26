from __future__ import annotations

import os
import subprocess


def summarize_with_pi(prompt: str) -> str:
    args = [
        os.environ.get("CP_INDEX_PI_BIN", "pi"),
        "--print",
        "--no-session",
        "--no-tools",
        "--no-context-files",
        "--no-skills",
        "--no-prompt-templates",
    ]

    model = os.environ.get("CP_INDEX_PI_MODEL")
    if model:
        args.extend(["--model", model])

    try:
        result = subprocess.run(
            args,
            input=prompt,
            text=True,
            capture_output=True,
            timeout=int(os.environ.get("CP_INDEX_PI_TIMEOUT", "300")),
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Pi command not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Pi command timed out after {exc.timeout} seconds.") from exc

    if result.returncode != 0:
        error = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(
            f"Pi command failed with exit code {result.returncode}: {error}"
        )

    summary = result.stdout.strip()
    if not summary:
        raise RuntimeError("Pi command completed but returned no summary on stdout.")
    return summary
