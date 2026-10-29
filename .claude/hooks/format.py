"""PostToolUse (Edit|Write): formata Python e valida cenários/golden set logo após cada edição.

Se algo falhar, o erro volta para o Claude (exit 2) para ele corrigir na hora.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from _common import block, project_dir, project_python, read_payload, run


def main() -> None:
    file_path = (read_payload().get("tool_input") or {}).get("file_path") or ""
    if not file_path:
        return
    try:
        rel = Path(file_path).resolve().relative_to(project_dir().resolve())
    except ValueError:
        return  # arquivo fora do projeto
    py = project_python()

    if rel.suffix == ".py":
        fmt = run([py, "-m", "ruff", "format", str(project_dir() / rel)])
        if "No module named" in fmt.stderr:
            return  # ruff não instalado neste ambiente
        run([py, "-m", "ruff", "check", "--fix", "--quiet", str(project_dir() / rel)])
        check = run([py, "-m", "ruff", "check", str(project_dir() / rel)])
        if check.returncode != 0:
            block(f"ruff encontrou problemas em {rel}:\n{check.stdout}{check.stderr}")

    elif rel.parts and rel.parts[0] == "scenarios" and rel.suffix in {".yaml", ".yml", ".json"}:
        result = run([py, "-m", "voice_eval.cli", "validate"])
        if result.returncode != 0:
            block(f"Cenário inválido após editar {rel}:\n{result.stderr}{result.stdout}")

    elif rel.as_posix() == "evals/cases.yaml":
        result = run([py, "-m", "voice_eval.cli", "run-evals", "--backend", "keyword"])
        if result.returncode != 0:
            block(f"Golden set (backend keyword) falhou após editar {rel}:\n{result.stdout}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"format.py ignorado por erro interno: {exc}", file=sys.stderr)
