<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — engineering practices
-->
<!-- tier0v2:hand-written pending-regeneration -->

# Engineering practices

**Repository:** Circuit Technology. **Written:** 2026-12-08, by hand from measured facts, as the rights holder decided on 2026-12-06
(decision record sha256:6c2bcf36491ad424836860706d2c30f301b1649e7bbd8d1c423e87b103527cf0); it will be replaced by a generated document that reads the configuration and the CI results. Status is `implements`
(the practice runs, with the evidence named) or `planned`, with the condition that brings it in. Repository-level practices
are introduced in waves; practices that need runtime code, a package or a release arrive with them.

| Area | Practice | Status | Evidence |
|---|---|---|---|
| Correctness | Static typing: mypy in strict mode over the tooling and the tests | implements | `make ci` (preflight check `mypy`) |
| Correctness | Linting and formatting: Ruff | implements | preflight checks `ruff` and `format` |
| Correctness | Tests of every repository control through real entry points | implements | `tests/`, `make test-ci` |
| Correctness | Statement and branch coverage gated at 100 % | implements | `pyproject.toml` (`fail_under = 100`), `make test-ci` |
| Correctness | Random order of the tests; a warning fails its test | implements | `pyproject.toml`, `make test-ci` |
| Correctness | Imports of the tools in one direction | implements | `make import-layers` (preflight check `import-layers`) |
| Correctness | Dependencies declared and used | implements | `make declared-dependencies` (preflight check `declared-dependencies`) |
| Correctness | Docstrings that agree with their signatures | implements | `make documented-signatures` (preflight check `documented-signatures`) |
| Correctness | Unused code refused where it is certain, listed where it is not | implements | `make dead-code` (preflight check `dead-code`) |
| Correctness | A ceiling of complexity that may only fall | implements | `pyproject.toml` (`max-complexity`), preflight check `ruff` |
| Correctness | Mutation testing | planned | with the first runtime code |
| Correctness | Property-based testing | planned | with the first runtime code |
| Correctness | Fuzzing | planned | with the first runtime code that reads external input |
| Correctness | Benchmarks with tracked results | planned | with the first runtime code |
| Security | Code scanning: CodeQL on every push | implements | `.github/workflows/codeql.yml` |
| Security | Static security analysis: Bandit | implements | `make source-audit` in the security audit workflow |
| Security | Secret scanning: Gitleaks | implements | `make source-audit` in the security audit workflow |
| Security | Dependency advisories: pip-audit and osv-scanner over every lock; Dependabot | implements | `make dependency-audits`, `.github/dependabot.yml` |
| Security | Hash-pinned dependency locks | implements | `requirements-*.txt` installed with `--require-hashes` |
| Security | Software bill of materials (CycloneDX) | implements | `make sbom` |
| Security | Signed releases and build provenance | planned | with the first release |
| Security | Signed commits | planned | when the signing keys are issued |
| Security | CI runners audited for network egress: Harden-Runner in audit mode in every job | implements | `.github/workflows/` |
| Security | Dependency review of every pull request | implements | `.github/workflows/dependency-review.yml` |
| Security | Local code rules: Semgrep, each rule tested on a planted violation | implements | `make semgrep` |
| Security | Published OpenSSF Scorecard results | planned | repository-level; introduced in the current practice waves |
| Reproducibility | Pinned toolchain and locked environments, rebuilt as in CI | implements | `workflow-provenance.json`, `dependency-provenance.json` |
| Reproducibility | Byte-identical rebuilds of distributions | planned | with the first distribution |
| Reproducibility | Development container equal to the environment of the workflows | implements | `.devcontainer/`; `tests/test_devcontainer.py` |
| Review and process | Author's review of every change against the written rules before it lands | implements | records kept by the maintainers |
| Review and process | Pre-commit hooks | implements | `.pre-commit-config.yaml` |
| Review and process | Spelling, Markdown, YAML, TOML, shell scripts, prose and commit subjects checked | implements | `.pre-commit-config.yaml` |
| Review and process | Licence and copyright on every file (REUSE) | implements | preflight check `reuse` |
| Documentation | Documentation site built with link and content checks, published on GitHub Pages | implements | `make docs`; the `pages` job of `.github/workflows/docs.yml` |
| Documentation | Every built page checked with axe-core against WCAG 2.2 A and AA | implements | `make accessibility`; `.github/workflows/docs.yml` |
| Documentation | Plain index of the documentation, `llms.txt` | implements | `tools/documentation_hooks.py` |
| Documentation | External links checked weekly | implements | `make link-check`; `.github/workflows/link-check.yml` |
| Documentation | Changelog, with one fragment for each change since the last entry | implements | [CHANGELOG.md](CHANGELOG.md); `changelog.d/` |
| Documentation | Citation metadata | implements | [CITATION.cff](CITATION.cff) |
| Process | OpenSSF Best Practices criteria | implements | [project 17592](https://www.bestpractices.dev/projects/17592), passing level |
