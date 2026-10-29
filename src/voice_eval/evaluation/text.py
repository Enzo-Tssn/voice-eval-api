"""Normalização e busca de termos em texto transcrito."""

from __future__ import annotations

import re
import unicodedata


def normalize(text: str) -> str:
    """Minúsculas, sem acentos, espaços colapsados. Transcrições variam muito em acentuação."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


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
