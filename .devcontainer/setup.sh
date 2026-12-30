#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — development container setup
#
# Builds, from the root of the repository, the environment that the workflows build: their release of uv, checked before
# it is unpacked, both locked Python environments and the native tools. tests/test_devcontainer.py keeps the two equal.
set -euo pipefail

readonly UV_VERSION="0.14.0"
readonly UV_SHA256="5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9"
readonly ARCHIVE="uv-x86_64-unknown-linux-gnu.tar.gz"
readonly TOOLS="${PWD}/.tool-cache/devcontainer"

export PRE_COMMIT_HOME="${PWD}/.tool-cache/pre-commit"
export PYTHONDONTWRITEBYTECODE="1"
export TMPDIR="${PWD}/.tool-cache/tmp"
export UV_CACHE_DIR="${PWD}/.tool-cache/uv-cache"
export UV_LINK_MODE="hardlink"
export UV_PYTHON_INSTALL_DIR="${PWD}/.tool-cache/python"
export PATH="${TOOLS}:${PATH}"

mkdir -p .tool-cache/tmp .tool-cache/uv-cache .tool-cache/pre-commit .tool-cache/reports
mkdir -p "${TOOLS}"
curl --fail --location --proto '=https' --tlsv1.2 --retry 4 --retry-connrefused --retry-max-time 120 --max-time 120 --max-filesize 17300110 --output "${TOOLS}/${ARCHIVE}" \
  "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/${ARCHIVE}"
printf '%s  %s\n' "${UV_SHA256}" "${TOOLS}/${ARCHIVE}" | sha256sum --check --strict
tar --extract --gzip --file "${TOOLS}/${ARCHIVE}" --directory "${TOOLS}" --strip-components=1 "${ARCHIVE%.tar.gz}/uv"
uv venv --python 3.13.18 .venv
uv pip sync --require-hashes --build-constraints requirements-dev.txt --python .venv/bin/python requirements-dev.txt
uv venv --python 3.12.16 .tool-cache/python-rejection
uv pip sync --require-hashes --python .tool-cache/python-rejection/bin/python requirements-rejection.txt
make native-tools
