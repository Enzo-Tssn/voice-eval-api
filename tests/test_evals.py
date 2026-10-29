"""O golden set precisa passar 100% no backend offline: é a regressão de regras + pontuação."""

from pathlib import Path

from voice_eval.evals import format_report, load_cases, run_cases

CASES = Path(__file__).resolve().parent.parent / "evals" / "cases.yaml"


async def test_golden_cases_pass_with_keyword_backend(service):
    cases = load_cases(CASES)
    results, skipped = await run_cases(cases, service, "keyword")
    failures = [r for r in results if not r.ok]
    assert not failures, format_report(results, skipped)
    assert skipped >= 1  # há casos exclusivos do LLM (paráfrases e negações)


def test_every_question_has_golden_coverage(repo):
    covered = {(c.scenario, c.question) for c in load_cases(CASES)}
    for scenario in repo.list():
        for question in scenario.questions:
            assert (scenario.id, question.id) in covered, (
                f"{scenario.id}/{question.id} não tem casos em evals/cases.yaml"
            )


def test_every_question_has_an_injection_case_and_a_passing_case():
    cases = load_cases(CASES)
    by_question: dict[str, list] = {}
    for c in cases:
        by_question.setdefault(c.question, []).append(c)
    for question, items in by_question.items():
        assert any(c.expect.passed is True for c in items), f"{question}: falta caso ideal"
        assert any(c.expect.passed is False for c in items), f"{question}: falta caso reprovado"
