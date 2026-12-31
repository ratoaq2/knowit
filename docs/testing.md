# Testing

```bash
uv run pytest -q --tb=short tests
bash scripts/test.sh
```

## Recorded backend output

- The fixtures in `tests/conftest.py` monkeypatch the `Executor` of each provider. The executor then
  replays recorded JSON, XML, or YAML data and does not run a real binary. Thus most tests do not need
  mediainfo, ffmpeg, or mkvmerge.
- Each file in `tests/data/<provider>/` pairs the raw provider output with the expected parsed result.
  `assert_expected` in `tests/__init__.py` compares the structures.
- The repo holds no media files. `.gitignore` excludes `*.mkv`.
- To add a regression test from a user report, use `scripts/import_report.py`. See
  `docs/bug-reports.md`.

## Real media

The `*_real_media` tests download the Matroska test suite. They need the real tools. CI installs them with
`apt-get install mediainfo ffmpeg mkvtoolnix`.

## Dependency versions and platforms

The `test` job in `.github/workflows/test.yml` uses the versions in `uv.lock`, on Linux only. The `compat`
job runs the tests on Linux, macOS, and Windows, with two sets of versions:

- `lowest`: the lowest backend and language libraries that `pyproject.toml` allows.
- `highest`: the newest release of each runtime dependency.

The workflow also runs each week. Thus a new release of a dependency that breaks knowit makes CI fail before
users report it. pymediainfo bundles libmediainfo in its wheels. When knowit finds no other libmediainfo, it loads
this bundled library. Use only the public pymediainfo API. Its private methods change between releases (issue #262).

To run the same check on your computer, use a separate environment. `uv pip install` changes the active
environment.

```bash
export UV_PROJECT_ENVIRONMENT=/tmp/knowit-highest
uv sync --locked
uv pip install --python "$UV_PROJECT_ENVIRONMENT" --upgrade -r pyproject.toml
uv run --no-sync pytest -q --tb=short tests
```

## YAML cases

The rule and property unit tests (`tests/test_resolution.py`, `tests/test_audiochannels.py`,
`tests/test_properties.py`) get their cases from `parameters_from_yaml()` and the `tests/test_*.yml`
files. To add a case, add it to the YAML file. Do not write a new test function.
