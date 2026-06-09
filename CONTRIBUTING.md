# Contributing to OpenAgentEval

Thank you for your interest! This document covers how to contribute.

## Development Setup

1. Fork the repository
2. Clone your fork
3. Follow the [Quick Start](README.md#quick-start) instructions

## Adding an Evaluator

1. Create `backend/app/evaluators/my_evaluator.py`
2. Implement `BaseEvaluator` and decorate with `@register`
3. Import it in `backend/app/evaluators/__init__.py`
4. Add tests in `backend/tests/evaluators/test_my_evaluator.py`
5. Document in `docs/evaluators.md`

## Adding a Provider

1. Create `backend/app/providers/my_provider.py`
2. Implement `BaseProvider` and decorate with `@register_provider`
3. Import it in `backend/app/providers/__init__.py`
4. Add pricing data in `cost_per_token()`
5. Add integration tests

## Pull Request Process

1. Branch from `main`
2. Write tests for new code
3. Run `ruff check .` and `mypy app/`
4. Ensure `pytest tests/` passes
5. Open a PR with a clear description

## Code Style

- Python: `ruff` for formatting and linting, `mypy` for type checking
- TypeScript: ESLint + TypeScript strict mode
- Commits: conventional commits format (`feat:`, `fix:`, `docs:`, etc.)

## Reporting Issues

Please use GitHub Issues with:
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, Docker version)
