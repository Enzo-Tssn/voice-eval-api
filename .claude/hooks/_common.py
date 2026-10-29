"""Utilitários dos hooks. Só biblioteca padrão: hooks não podem depender do venv."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def project_dir() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[2]


def project_python() -> str:
    """Prefere o Python do .venv do projeto (Windows ou Linux/macOS); senão o atual."""
    root = project_dir()
    for candidate in (root / ".venv" / "Scripts" / "python.exe", root / ".venv" / "bin" / "python"):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def read_payload() -> dict:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def run(args: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    root = project_dir()
    env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        args,
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def block(message: str) -> None:
    """Exit 2: o stderr volta para o Claude, que corrige e tenta de novo."""
    print(message.strip(), file=sys.stderr)
    sys.exit(2)
