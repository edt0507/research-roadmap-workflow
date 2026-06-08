# Contributing Guide

Thanks for your interest in contributing.

## Development Setup

1. Create and activate virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

2. Run tests.

```powershell
pytest -q
```

## Coding Rules

- Keep changes focused and small.
- Add/adjust tests for behavior changes.
- Do not commit secrets or API keys.
- Do not commit runtime outputs under `outputs/`.

## Pull Request Checklist

- [ ] Tests pass locally.
- [ ] README/docs updated if behavior changed.
- [ ] No sensitive data committed.
- [ ] Changelog entry added if user-facing behavior changed.

## Commit Message Convention

Recommended prefixes:

- `feat:` new feature
- `fix:` bug fix
- `docs:` documentation
- `test:` tests
- `refactor:` code cleanup without behavior change
