# Baseline Test Report

Date: 2026-07-21

Branch: `feat/velvet-signal-pipeline`

Baseline commit: `6b8d48c` (`docs: default config, art-bible template, and README`)

## Environment

| Tool | Observed version |
|---|---|
| Python | 3.13.1 (`.venv/bin/python --version`) |
| uv | 0.5.9 (`uv --version`) |
| Git LFS | 3.7.1 (`git lfs version`) |

The project declares Python 3.12 or newer in `pyproject.toml`; Python 3.13.1
satisfies that constraint.

## Baseline command

```bash
PYTHONHASHSEED=0 uv run pytest -q
```

Fresh result before migration changes:

```text
.......................                                                  [100%]
23 passed in 0.08s
```

Exit status: `0`.

The previously supplied baseline was also 23 passing tests (reported in 0.25s).
Elapsed time is informational; the behavioral baseline is the same 23-test pass.

## Covered legacy behavior

The baseline exercises:

- package import and version metadata;
- configuration defaults and YAML overrides;
- art-bible and palette validation;
- deterministic `SpeciesBrief` generation;
- deterministic fake image and mesh adapters;
- adapter lookup;
- species path helpers and legacy `APPROVED` markers;
- horizontal equal-width view splitting;
- generate → approve → convert orchestration; and
- the Typer CLI flow, including skipping an unapproved species.

## Migration acceptance rule

Every Milestone A behavioral commit must keep this legacy suite green and add focused
tests for its new contract. The ordinary test command must remain independent of
Blender and must not import `bpy`.
