"""Stop: antes de encerrar o turno, roda os testes se houve mudança em código, cenários ou evals.

`stop_hook_active` evita laço infinito: se o Claude já foi reacionado por este hook uma vez e
ainda não consertou, deixamos parar e o erro fica visível para a pessoa.
"""

from __future__ import annotations

import subprocess
import sys

from _common import block, project_python, read_payload, run

WATCHED = ["src", "tests", "scenarios", "evals", "docs/contract.example.json"]


def main() -> None:
    if read_payload().get("stop_hook_active"):
        return

    status = run(["git", "status", "--porcelain", "--", *WATCHED])
    if status.returncode != 0 or not status.stdout.strip():
        return  # nada relevante mudou (ou não é um repositório git)

    result = run([project_python(), "-m", "pytest", "-x", "-q", "--no-header"], timeout=150)
    if "No module named pytest" in result.stderr:
        return
    if result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-40:])
        block(f"Os testes falharam. Corrija antes de encerrar:\n{tail}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"run_tests.py ignorado por erro interno: {exc}", file=sys.stderr)
