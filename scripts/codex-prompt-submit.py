#!/usr/bin/env python3
"""Return Codex prompt context without requiring a shell or WSL startup."""

import json
import subprocess
import sys
from pathlib import Path


BACKEND_TIMEOUT = 2.0


def main() -> None:
    runtime = Path(__file__).resolve().parent
    payload = sys.stdin.buffer.read()
    contexts = []
    for name in ("prompt-context.py", "openwiki-context.py"):
        try:
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(runtime / name)],
                input=payload,
                capture_output=True,
                timeout=BACKEND_TIMEOUT,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            text = result.stdout.decode("utf-8", errors="replace").strip()
            if text:
                contexts.append(text)
    output = {}
    if contexts:
        output = {"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "\n".join(contexts),
        }}
    # Write UTF-8 explicitly, independent of the parent console code page.
    sys.stdout.buffer.write((json.dumps(output, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
