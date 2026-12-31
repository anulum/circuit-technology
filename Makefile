# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — repository identity and validation foundation

.PHONY: accessibility changelog docs licence metadata source-provenance
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

docs: .venv/bin/mkdocs
	.venv/bin/python tools/check_documentation.py --root . --configuration-only --json
	.venv/bin/mkdocs build --strict --clean --config-file mkdocs.yml
	.venv/bin/python tools/check_documentation.py --root . --json

accessibility: docs
	.venv/bin/python tools/check_accessibility.py --root . --json

# Compile the changelog fragments into CHANGELOG.md for VERSION, without their headers, and remove them.
changelog: .venv/bin/towncrier
	test -n "$(VERSION)"
	.venv/bin/towncrier build --yes --version "$(VERSION)"
	mkdir -p .tool-cache/tmp
	sed --null-data --regexp-extended 's/\n- <!--\n(  [^\n]+\n){7}  -->\n\n  /\n- /g; s/\n{3,}/\n\n/g; s/\n+$$/\n/' CHANGELOG.md > .tool-cache/tmp/CHANGELOG.md
	cp .tool-cache/tmp/CHANGELOG.md CHANGELOG.md

licence: .venv/bin/reuse
	.venv/bin/reuse --no-multiprocessing lint

metadata: .venv/bin/python
	.venv/bin/python tools/check_repository_metadata.py --root . --json

source-provenance: .venv/bin/python
	.venv/bin/python tools/check_source_provenance.py --root . --json

.PHONY: structure import-layers declared-dependencies documented-signatures dead-code

structure: import-layers declared-dependencies documented-signatures dead-code

# The first command prints a module of tools without its line in pyproject.toml after "<".
import-layers: .venv/bin/lint-imports
	diff <(basename --multiple --suffix=.py tools/*.py | sort) <(sed --quiet '/^layers = \[$$/,/^\]$$/s/^    "tools\.\(.*\) | (\1)",$$/\1/p' pyproject.toml | sort)
	.venv/bin/lint-imports --no-cache --no-logo

declared-dependencies: .venv/bin/deptry
	.venv/bin/deptry --no-ansi tools tests

documented-signatures: .venv/bin/pydoclint
	.venv/bin/pydoclint tools tests

# The first command refuses what is certain. The second lists the names that no tool uses and refuses nothing.
dead-code: .venv/bin/vulture
	.venv/bin/vulture --min-confidence 90 tools tests
	.venv/bin/vulture tools || test $$? -eq 3

# A server that is unavailable for a moment does not fail a download; a missing file still fails at once.
DOWNLOAD := curl --fail --location --proto '=https' --tlsv1.2 --retry 4 --retry-connrefused --retry-max-time 120

.PHONY: native-tools native-tools-check

native-tools-check: .venv/bin/python
	.venv/bin/python tools/bootstrap_native_tools.py --root . --json

native-tools: .venv/bin/python .tool-cache/native-downloads/actionlint_1.7.12_linux_amd64.tar.gz .tool-cache/native-downloads/gitleaks_8.30.1_linux_x64.tar.gz .tool-cache/native-downloads/vale_3.33.2_Linux_64-bit.tar.gz .tool-cache/native-downloads/osv-scanner_2.8.1_linux_amd64 .tool-cache/native-downloads/osv-scanner_2.8.1_LICENSE
	.venv/bin/python tools/bootstrap_native_tools.py --root . --install --json

.tool-cache/native-downloads/actionlint_1.7.12_linux_amd64.tar.gz:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 2353908 --output $@.part https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_amd64.tar.gz || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' '8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

.tool-cache/native-downloads/gitleaks_8.30.1_linux_x64.tar.gz:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 8230402 --output $@.part https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' '551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

.tool-cache/native-downloads/vale_3.33.2_Linux_64-bit.tar.gz:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 13997699 --output $@.part https://github.com/vale-cli/vale/releases/download/v3.33.2/vale_3.33.2_Linux_64-bit.tar.gz || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' 'ef04b950da574cc8eda6bc51293e49efae84026a6a8df7928a7f8ca0333af706' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

.tool-cache/native-downloads/osv-scanner_2.8.1_linux_amd64:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 180 --max-filesize 62931104 --output $@.part https://github.com/google/osv-scanner/releases/download/v2.8.1/osv-scanner_linux_amd64 || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' '57f5f728d1d2e5fe74c38e9e900d3ce707316b206360cfc3a798eb997d183b1f' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

.tool-cache/native-downloads/osv-scanner_2.8.1_LICENSE:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 11358 --output $@.part https://raw.githubusercontent.com/google/osv-scanner/1ee9155198d8701459969e99cf07c9520a7f2111/LICENSE || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

.PHONY: dependencies

dependencies: .venv/bin/python
	.venv/bin/python tools/check_dependency_alignment.py --root . --json

.PHONY: workflows inventory preflight ci hook-check source-audit dependency-audits sbom test-ci

workflows: .venv/bin/python
	.venv/bin/python tools/check_workflow_policy.py --root . --json

inventory: .venv/bin/python
	.venv/bin/python tools/check_repository_inventory.py --root . --mode verify --json

preflight: .venv/bin/python
	.venv/bin/python tools/preflight.py --root . --profile local-scaffold --json

ci: preflight

hook-check: .venv/bin/pre-commit
	.venv/bin/pre-commit run --all-files --show-diff-on-failure

dependency-audits: .venv/bin/pip-audit native-tools-check
	.venv/bin/pip-audit --strict --require-hashes --no-deps --disable-pip --cache-dir .tool-cache/pip-audit --progress-spinner off --timeout 15 -r requirements-dev.txt
	.venv/bin/pip-audit --strict --require-hashes --no-deps --disable-pip --cache-dir .tool-cache/pip-audit --progress-spinner off --timeout 15 -r requirements-rejection.txt
	.tool-cache/native/bin/osv-scanner scan source --config=/dev/null --no-resolve --all-vulns --lockfile requirements.txt:requirements-dev.txt --lockfile requirements.txt:requirements-rejection.txt

source-audit: dependencies source-provenance workflows native-tools-check dead-code .venv/bin/bandit .venv/bin/zizmor
	.venv/bin/python tools/preflight_checks.py --root . --check gitleaks --json
	.venv/bin/bandit -r tools -q
	.tool-cache/native/bin/actionlint -color -shellcheck=
	.venv/bin/zizmor --offline --no-config --no-ignores --strict-collection .github/workflows
	$(MAKE) dependency-audits

sbom: dependencies .venv/bin/cyclonedx-py .venv/bin/reuse
	mkdir -p .tool-cache/reports
	.venv/bin/cyclonedx-py environment .venv/bin/python --output-reproducible --output-format JSON --output-file .tool-cache/reports/tooling.cdx.json
	.venv/bin/python tools/preflight_checks.py --root . --check source-spdx --json

# The commit decides the order of the tests, so a failure on another computer can be repeated.
TEST_SEED ?= $(shell printf '%d' 0x$$(git rev-parse HEAD | cut --characters=1-8))

test-ci: .venv/bin/python
	mkdir -p .tool-cache/ci-coverage .tool-cache/reports
	COVERAGE_FILE=$(CURDIR)/.tool-cache/ci-coverage/data .venv/bin/python -m coverage erase
	COVERAGE_FILE=$(CURDIR)/.tool-cache/ci-coverage/data .venv/bin/python -m coverage run --branch --parallel-mode -m pytest -q --randomly-seed=$(TEST_SEED) --basetemp=.tool-cache/ci-tests
	COVERAGE_FILE=$(CURDIR)/.tool-cache/ci-coverage/data .venv/bin/python -m coverage combine .tool-cache/ci-coverage
	COVERAGE_FILE=$(CURDIR)/.tool-cache/ci-coverage/data .venv/bin/python -m coverage report --fail-under=100
	COVERAGE_FILE=$(CURDIR)/.tool-cache/ci-coverage/data .venv/bin/python -m coverage json -o .tool-cache/reports/coverage.json

.PHONY: semgrep link-check

semgrep:
	bash tools/semgrep_check.sh

.tool-cache/native-downloads/lychee-x86_64-unknown-linux-gnu.tar.gz:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 7626970 --output $@.part https://github.com/lycheeverse/lychee/releases/download/lychee-v0.24.2/lychee-x86_64-unknown-linux-gnu.tar.gz || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' '1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

link-check: .tool-cache/native-downloads/lychee-x86_64-unknown-linux-gnu.tar.gz
	mkdir -p .tool-cache/link-check
	tar --extract --gzip --file $< --directory .tool-cache/link-check --strip-components=1 lychee-x86_64-unknown-linux-gnu/lychee
	printf '%s  %s\n' '87e6e75195df5753f08c53b5c0a13694b8328edd8df009914ae9e29b5000162d' .tool-cache/link-check/lychee | sha256sum --check --strict
	.tool-cache/link-check/lychee --config lychee.toml --no-progress -- $$(git ls-files '*.md')

.PHONY: second-types

.tool-cache/native-downloads/pyright-1.1.414.tgz:
	mkdir -p .tool-cache/native-downloads
	$(DOWNLOAD) --max-time 90 --max-filesize 4226827 --output $@.part https://registry.npmjs.org/pyright/-/pyright-1.1.414.tgz || { rm -f -- $@.part; exit 1; }
	printf '%s  %s\n' 'bf5f473f6167c0d14175492c3263d783b4489a6956e1c06c18e15228e3a3fa42' '$@.part' | sha256sum --check --strict || { rm -f -- $@.part; exit 1; }
	mv $@.part $@

# Pyright reads the settings of pyproject.toml. The archive is verified again, because it may come from a cache.
second-types: .venv/bin/python .tool-cache/native-downloads/pyright-1.1.414.tgz
	printf '%s  %s\n' 'bf5f473f6167c0d14175492c3263d783b4489a6956e1c06c18e15228e3a3fa42' '.tool-cache/native-downloads/pyright-1.1.414.tgz' | sha256sum --check --strict
	rm -rf -- .tool-cache/pyright
	mkdir -p .tool-cache/pyright
	tar --extract --gzip --file .tool-cache/native-downloads/pyright-1.1.414.tgz --directory .tool-cache/pyright --strip-components=1
	node .tool-cache/pyright/index.js --project pyproject.toml

.PHONY: platform-environment test-platform

# The other test files start the tools, which admit Python 3.13.18 alone, read the built site or need a program for x86-64.
PLATFORM_TESTS := \
	tests/test_changelog_fragments.py \
	tests/test_command_runner.py \
	tests/test_documentation_policy.py \
	tests/test_prototyping_board_profile_schema.py \
	tests/test_pytest_settings.py \
	tests/test_repository_git.py \
	tests/test_repository_policy.py \
	tests/test_repository_tree.py \
	tests/test_technology_schemas.py \
	tests/test_workflow_policy.py \
	tests/test_workflow_rules.py \
	tests/test_workflow_yaml.py

# shellcheck-py and taplo have no file for ARM, and none of these tests uses them.
platform-environment:
	test -n "$(PLATFORM_PYTHON)"
	test ! -e .venv
	mkdir -p .tool-cache
	awk '/^(shellcheck-py|taplo)==/ {skip = 1; next} /^[A-Za-z0-9]/ {skip = 0} !skip' requirements-dev.txt > .tool-cache/platform.lock
	uv venv --python "$(PLATFORM_PYTHON)" .venv
	uv pip sync --require-hashes --only-binary :all: --python .venv/bin/python .tool-cache/platform.lock

test-platform:
	.venv/bin/python -m pytest -q --randomly-seed=$(TEST_SEED) --basetemp=.tool-cache/platform-tests $(PLATFORM_TESTS)
