---
paths:
  - "knowit/api.py"
  - "knowit/__init__.py"
  - "knowit/result.py"
---

# Public API: keep it stable

Other applications (Bazarr, Medusa, subliminal) call knowit as a library. The public names are `know()`,
`dependencies()`, `initialize()`, `KnowitException`, and the result types in `knowit/result.py`. Do not break
them without a major version. The contract is in "Public API" in `docs/architecture.md`.
"Python API" in `docs/usage.md` lists the keys of the options `dict`. Update it when a key changes.
