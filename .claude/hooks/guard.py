"""PreToolUse (Bash): barra commits que vazariam segredos, áudios ou transcrições de alunos.

Instruções em CLAUDE.md podem ser esquecidas; este hook é a garantia determinística.
"""

from __future__ import annotations

import re
import subprocess
import sys

from _common import block, read_payload, run

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"OPENAI_API_KEY\s*=\s*['\"]?[A-Za-z0-9_\-]{16,}"),
    re.compile(r"""(?i)api[_-]?key\s*[:=]\s*['"][A-Za-z0-9_\-]{20,}['"]"""),
]
SENSITIVE_FILES = re.compile(r"\.(wav|mp3|m4a|webm|jsonl)$", re.IGNORECASE)
ENV_FILE = re.compile(r"(^|[\s/\\])\.env(?!\.example)(\s|$|\.)")


def main() -> None:
    command = (read_payload().get("tool_input") or {}).get("command", "")

    if re.search(r"\bgit\s+add\b", command) and ENV_FILE.search(command):
        block("Bloqueado: não faça `git add` do arquivo .env (contém segredos).")

    if not re.search(r"\bgit\s+commit\b", command):
        return

    try:
        names = run(["git", "diff", "--cached", "--name-only"]).stdout.splitlines()
        diff = run(["git", "diff", "--cached", "-U0"]).stdout
    except (OSError, subprocess.SubprocessError):
        return  # sem git disponível: não há o que verificar

    sensitive = [n for n in names if SENSITIVE_FILES.search(n)]
    if sensitive:
        block(
            "Bloqueado: arquivos de áudio/log no commit (podem conter dados de alunos, LGPD): "
            + ", ".join(sensitive)
            + ". Remova do stage (`git restore --staged <arquivo>`)."
        )

    for line in diff.splitlines():
        is_added = line.startswith("+") and not line.startswith("+++")
        if is_added and any(p.search(line) for p in SECRET_PATTERNS):
            block(
                "Bloqueado: parece haver uma chave de API no diff do commit. "
                "Remova o segredo, use variáveis de ambiente e, se ele já vazou, revogue a chave."
            )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # um hook quebrado não pode travar o trabalho
        print(f"guard.py ignorado por erro interno: {exc}", file=sys.stderr)
