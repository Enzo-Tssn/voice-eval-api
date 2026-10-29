from voice_eval.evaluation.text import find_terms, normalize, quotes_text


def test_normalize_strips_accents_case_and_spaces():
    assert normalize("  Punção   do BRAÇO ") == "puncao do braco"


def test_find_terms_matches_word_start_and_ignores_accents():
    assert find_terms("Vou calçar as LUVAS agora", ["luva"]) == ["luva"]
    assert find_terms("Faço a assepsia", ["assepsia"]) == ["assepsia"]
    assert find_terms("Preciso de álcool", ["alcool"]) == ["alcool"]


def test_find_terms_does_not_match_inside_words():
    assert find_terms("uma cobertura boa", ["ertura", "luva"]) == []
    assert find_terms("Salvador", ["alva"]) == []


def test_find_terms_ignores_empty_terms():
    assert find_terms("qualquer coisa", ["", "   "]) == []


def test_quotes_text_requires_quote_to_come_from_text():
    assert quotes_text("Bom dia! Qual é o seu nome completo?", "qual e o seu nome")
    assert quotes_text("Vou explicar, é rápido e fique parado.", "vou explicar... fique parado")
    assert not quotes_text("Bom dia.", "qual e o seu nome")
    assert not quotes_text("Bom dia.", "")
    assert not quotes_text("Salvador", "alva")
