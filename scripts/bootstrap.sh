#!/usr/bin/env bash
# Prepara o projeto depois de copiado: ativa a configuração do Claude Code, inicia o git
# (primeiro commit com a SUA identidade) e instala as dependências. Pode rodar de novo sem risco.
#
#   bash scripts/bootstrap.sh          # Git Bash (Windows), Linux ou macOS
#
# Por que existe: ferramentas remotas não podem criar `.claude/`, `.github/` nem `.git/`. Por isso a
# configuração do Claude Code e a do GitHub viajam como `claude-config/` e `github-config/`, e este
# script as renomeia para `.claude/` e `.github/`.
set -euo pipefail
cd "$(dirname "$0")/.."

step() { printf '\n==> %s\n' "$1"; }

# 1) Pastas de configuração: Claude Code (hooks, regras, skills, subagents) e GitHub (CI).
for pair in "claude-config:.claude" "github-config:.github"; do
  src="${pair%%:*}"; dst="${pair##*:}"
  if [ -d "$src" ] && [ ! -e "$dst" ]; then
    step "Ativando $dst ($src -> $dst)"
    mv "$src" "$dst"
  elif [ -d "$src" ]; then
    echo "AVISO: $src/ e $dst/ existem ao mesmo tempo; mantive ambos. Confira e apague o que sobrar."
  fi
done

# 2) Git: repositório novo e primeiro commit.
if [ ! -d .git ]; then
  if [ -z "$(git config user.name || true)" ] || [ -z "$(git config user.email || true)" ]; then
    echo "ERRO: o git não sabe quem é você. Configure e rode de novo:" >&2
    echo '  git config --global user.name  "Seu Nome"' >&2
    echo '  git config --global user.email "voce@exemplo.com"' >&2
    exit 1
  fi
  step "Iniciando o repositório git"
  git init -q -b main
  git add -A
  git commit -q -m "chore: esqueleto da voice-eval-api (FastAPI + OpenAI) com direcionamento do Claude Code"
  git log --oneline | head -1
fi

# 3) Ambiente Python.
PY_BIN=""
for candidate in python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1; then PY_BIN="$candidate"; break; fi
done
if [ -z "$PY_BIN" ]; then echo "ERRO: Python 3.10+ não encontrado no PATH." >&2; exit 1; fi

if [ ! -d .venv ]; then
  step "Criando o ambiente virtual (.venv)"
  "$PY_BIN" -m venv .venv
fi
if [ -x .venv/Scripts/python.exe ]; then VENV_PY=.venv/Scripts/python.exe; else VENV_PY=.venv/bin/python; fi

step "Instalando as dependências"
"$VENV_PY" -m pip install -q --disable-pip-version-check -e ".[dev]"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Criei o .env a partir do .env.example (preencha OPENAI_API_KEY quando for usar a OpenAI)."
fi

step "Rodando os testes (offline, sem chave)"
"$VENV_PY" -m pytest -q

cat <<'EOF'

Pronto. Próximos passos:
  1. Subir a API sem chave (modo offline):
       STT_BACKEND=mock EVALUATOR_BACKEND=keyword .venv/Scripts/voice-eval serve     (Linux/macOS: .venv/bin/voice-eval)
  2. Abrir o Claude Code aqui:  claude
  3. Publicar no GitHub:        veja a seção "Git e GitHub" do README.md
EOF
