"""Normalização e busca de termos em texto transcrito."""

from __future__ import annotations

import re
import unicodedata


def normalize(text: str) -> str:
    """Minúsculas, sem acentos, espaços colapsados. Transcrições variam muito em acentuação."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


def _words(text: str) -> str:
    """normalize() sem pontuação: "Que bom!" e "que bom" ficam iguais."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", normalize(text)).split())


def quotes_text(text: str, quote: str) -> bool:
    """True se `quote` é um trecho de `text`, tolerando acento, caixa, pontuação e reticências.

    Usado para conferir a `evidence` do LLM: ela precisa ter saído da fala do aluno. Cada
    fragmento separado por "..." deve aparecer, começando no início de uma palavra.
    """
    haystack = _words(text)
    fragments = [_words(f) for f in re.split(r"\.\.\.|…", quote)]
    fragments = [f for f in fragments if f]
    return bool(fragments) and all(
        re.search(rf"(?<![a-z0-9]){re.escape(f)}", haystack) for f in fragments
    )


def find_terms(text: str, terms: list[str]) -> list[str]:
    """Devolve os termos presentes no texto.

    Casa pelo início da palavra: "luva" encontra "luvas", mas "luva" não casa dentro de
    "cobertura". Não entende negação: "não vou lavar as mãos" ainda contém "lavar as maos".
    """
    haystack = normalize(text)
    found: list[str] = []
    for term in terms:
        needle = normalize(term)
        if needle and re.search(rf"(?<![a-z0-9]){re.escape(needle)}", haystack):
            found.append(term)
    return found
