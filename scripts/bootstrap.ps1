# Equivalente em PowerShell de scripts/bootstrap.sh (prefira o .sh se tiver o Git Bash).
#   powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
# Sem acentos de proposito: o PowerShell 5.1 le arquivos sem BOM como ANSI e estragaria o texto.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

function Step($msg) { Write-Host ""; Write-Host "==> $msg" -ForegroundColor Cyan }

# 1) Pastas de configuracao (viajam como claude-config/ e github-config/ porque ferramentas remotas
#    nao criam .claude/ nem .github/).
foreach ($pair in @(@("claude-config", ".claude"), @("github-config", ".github"))) {
    $src = $pair[0]; $dst = $pair[1]
    if ((Test-Path $src) -and -not (Test-Path $dst)) {
        Step "Ativando $dst ($src -> $dst)"
        Rename-Item $src $dst
    } elseif (Test-Path $src) {
        Write-Warning "$src/ e $dst/ existem ao mesmo tempo; mantive ambos. Confira e apague o que sobrar."
    }
}

# 2) Git: repositorio novo e primeiro commit.
if (-not (Test-Path ".git")) {
    $name = (git config user.name); $email = (git config user.email)
    if (-not $name -or -not $email) {
        Write-Error "O git nao sabe quem e voce. Rode: git config --global user.name 'Seu Nome'  e  git config --global user.email 'voce@exemplo.com'  e tente de novo."
    }
    Step "Iniciando o repositorio git"
    git init -q -b main
    git add -A
    git commit -q -m "chore: esqueleto da voice-eval-api (FastAPI + OpenAI) com direcionamento do Claude Code"
    git log --oneline | Select-Object -First 1
}

# 3) Ambiente Python.
$py = $null
foreach ($c in @("python", "py")) { if (Get-Command $c -ErrorAction SilentlyContinue) { $py = $c; break } }
if (-not $py) { Write-Error "Python 3.10+ nao encontrado no PATH." }

if (-not (Test-Path ".venv")) { Step "Criando o ambiente virtual (.venv)"; & $py -m venv .venv }
$venvPy = ".\.venv\Scripts\python.exe"

Step "Instalando as dependencias"
& $venvPy -m pip install -q --disable-pip-version-check -e ".[dev]"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Criei o .env a partir do .env.example (preencha OPENAI_API_KEY quando for usar a OpenAI)."
}

Step "Rodando os testes (offline, sem chave)"
& $venvPy -m pytest -q

Write-Host ""
Write-Host "Pronto. Proximos passos: suba a API (modo offline: defina STT_BACKEND=mock e EVALUATOR_BACKEND=keyword),"
Write-Host "abra o Claude Code com 'claude' e publique no GitHub (secao 'Git e GitHub' do README.md)."
