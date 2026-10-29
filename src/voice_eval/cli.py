"""Linha de comando: voice-eval {serve,validate,evaluate-text,run-evals}."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from voice_eval.config import Settings, get_settings
from voice_eval.errors import AppError, ConfigError, ScenarioError


def _settings_with(args: argparse.Namespace) -> Settings:
    settings = get_settings()
    updates: dict = {}
    if getattr(args, "backend", None):
        updates["evaluator_backend"] = args.backend
        # Para avaliar texto não é preciso transcrever: não exija chave só por causa do STT.
        updates["stt_backend"] = "mock"
    if getattr(args, "scenarios_dir", None):
        updates["scenarios_dir"] = Path(args.scenarios_dir)
    return settings.model_copy(update=updates)


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run(
        "voice_eval.main:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    from voice_eval.scenarios import ScenarioRepository

    directory = Path(args.scenarios_dir or get_settings().scenarios_dir)
    try:
        repo = ScenarioRepository(directory)
    except ScenarioError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    for s in repo.list():
        print(f"ok  {s.id} [{s.status}] - {len(s.questions)} perguntas")
    return 0


def cmd_evaluate_text(args: argparse.Namespace) -> int:
    from voice_eval.main import build_service

    service = build_service(_settings_with(args))
    result = asyncio.run(service.evaluate_text(args.scenario, args.question, args.text))
    print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    return 0


def cmd_run_evals(args: argparse.Namespace) -> int:
    from voice_eval.evals import format_report, load_cases, run_cases
    from voice_eval.main import build_service

    settings = _settings_with(args)
    service = build_service(settings)
    cases = load_cases(Path(args.cases))
    results, skipped = asyncio.run(run_cases(cases, service, settings.evaluator_backend))
    print(format_report(results, skipped))
    total = len(results)
    rate = (sum(r.ok for r in results) / total) if total else 0.0
    return 0 if rate >= args.min_agreement else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="voice-eval", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("serve", help="Sobe a API HTTP")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--reload", action="store_true")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("validate", help="Valida os arquivos de cenário")
    p.add_argument("--scenarios-dir")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("evaluate-text", help="Avalia uma transcrição (sem áudio)")
    p.add_argument("--scenario", required=True)
    p.add_argument("--question", required=True)
    p.add_argument("--text", required=True)
    p.add_argument("--backend", choices=["openai", "keyword"])
    p.add_argument("--scenarios-dir")
    p.set_defaults(func=cmd_evaluate_text)

    p = sub.add_parser("run-evals", help="Roda o golden set e compara com o esperado")
    p.add_argument("--cases", default="evals/cases.yaml")
    p.add_argument("--backend", choices=["openai", "keyword"])
    p.add_argument("--min-agreement", type=float, default=1.0)
    p.add_argument("--scenarios-dir")
    p.set_defaults(func=cmd_run_evals)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, ScenarioError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    except AppError as exc:
        print(f"ERRO [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
