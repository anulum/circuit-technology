# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — workflow job and action rules
"""Selected job roles, action contracts and controlled workflow reports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROVENANCE_SHA256 = "0347b1c887e7618704a557ff5bc2d077e0bc80758d406a8f7fc962768e823817"
ROLES = {
    "ci.yml": "correctness",
    "pre-commit.yml": "hook-parity",
    "docs.yml": "documentation",
    "security-audit.yml": "audit",
    "codeql.yml": "analysis",
    "sbom.yml": "inventory",
    "scorecard.yml": "analysis",
    "semgrep.yml": "rules",
    "dependency-review.yml": "review",
    "link-check.yml": "link-check",
    "platforms.yml": "platforms",
}
CHANGE_TRIGGERS: dict[str, object] = {"push": {}, "pull_request": {}, "workflow_dispatch": {}}
# A dependency review compares a pull request with its base. The external links are checked weekly and on
# request, never on a push: the outage of a foreign site must not block a change.
TRIGGERS: dict[str, dict[str, object]] = {
    "dependency-review.yml": {"pull_request": {}},
    "link-check.yml": {"schedule": [{"cron": "40 16 * * 4"}], "workflow_dispatch": {}},
}
# These jobs install no Python environment, so they carry no settings of it.
PLAIN_WORKFLOWS = frozenset(
    {"scorecard.yml", "semgrep.yml", "dependency-review.yml", "link-check.yml"}
)
# Audit mode records each job's outbound connections and blocks none; a block list follows from the records.
HARDEN_RUNNER = "step-security/harden-runner@2729a7c62761011636927c1fdd6ae297c79cf96c"
HARDEN_STEP: dict[str, object] = {
    "name": "Audit the runner's network egress",
    "uses": HARDEN_RUNNER,
    "with": {"egress-policy": "audit"},
}
DEPENDENCY_REVIEW = "actions/dependency-review-action@bbc44d14a204704ccc493733616cd1e93a0321ec"
CHECKOUT = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
SETUP_UV = "astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951"
CODEQL_INIT = "github/codeql-action/init@536ab0cf61cdc964bbc218ac93b5274e7c297b2c"
CODEQL_ANALYZE = "github/codeql-action/analyze@536ab0cf61cdc964bbc218ac93b5274e7c297b2c"
UPLOAD_PAGES = "actions/upload-pages-artifact@184611a949513b20f61dfa428290541c8711cfdf"
DEPLOY_PAGES = "actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346"
PAGES_JOB: dict[str, object] = {
    "name": "Publish the validated documentation",
    "if": "github.event_name == 'push' && github.ref == 'refs/heads/main'",
    "needs": ["validation"],
    "runs-on": "ubuntu-24.04",
    "timeout-minutes": 10,
    "permissions": {"pages": "write", "id-token": "write"},
    "environment": {
        "name": "github-pages",
        "url": "$" + "{{ steps.deployment.outputs.page_url }}",
    },
    "steps": [
        HARDEN_STEP,
        {"name": "Deploy the validated documentation", "id": "deployment", "uses": DEPLOY_PAGES},
    ],
}
#: Unchanged third-party files, pinned by the source check. They are no source of this repository, so they select no
#: language for the code analysis.
VENDORED_FILES = frozenset({"vendor/axe-core-4.14.1/axe.min.js"})
SCORECARD = (
    "docker://ghcr.io/ossf/scorecard-action@sha256:"
    "7a62770a1e88f3bcaed20cbf9a57206c6531eb77653e415ca3c3c6e8d140877b"
)
UV_CHECKSUM = "5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9"
UV_CHECKSUM_ARM = "8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef"
PLATFORMS_JOB: dict[str, object] = {
    "name": "Tests on Python $" + "{{ matrix.python }}, $" + "{{ matrix.architecture }}",
    "runs-on": "$" + "{{ matrix.runner }}",
    "timeout-minutes": 20,
    "strategy": {
        "fail-fast": False,
        "matrix": {
            "include": [
                {"python": python, "architecture": architecture, "runner": runner, "uv": checksum}
                for python, architecture, runner, checksum in (
                    ("3.14.11", "x86_64", "ubuntu-24.04", UV_CHECKSUM),
                    ("3.15.3", "x86_64", "ubuntu-24.04", UV_CHECKSUM),
                    ("3.13.18", "aarch64", "ubuntu-24.04-arm", UV_CHECKSUM_ARM),
                )
            ]
        },
    },
    "steps": [
        HARDEN_STEP,
        {
            "name": "Read the exact source",
            "uses": CHECKOUT,
            "with": {"persist-credentials": False, "fetch-depth": 0},
        },
        {
            "name": "Prepare local cache directories",
            "run": "mkdir -p .tool-cache/tmp .tool-cache/uv-cache",
        },
        {
            "name": "Select the verified uv release",
            "uses": SETUP_UV,
            "with": {
                "version": "0.14.0",
                "checksum": "$" + "{{ matrix.uv }}",
                "enable-cache": False,
                "download-from-astral-mirror": False,
            },
        },
        {
            "name": "Install the locked packages for this platform",
            "run": "make platform-environment",
            "env": {"PLATFORM_PYTHON": "$" + "{{ matrix.python }}"},
        },
        {"name": "Run the tests that hold on every platform", "run": "make test-platform"},
    ],
}
MAX_BYTES = 262_144


BASE_OPERATIONS: list[tuple[str, str]] = [
    ("uses", HARDEN_RUNNER),
    ("uses", "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"),
    (
        "run",
        "mkdir -p .tool-cache/tmp .tool-cache/uv-cache .tool-cache/pre-commit .tool-cache/reports",
    ),
    ("uses", "astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951"),
    (
        "run",
        "uv venv --python 3.13.18 .venv\nuv pip sync --require-hashes --build-constraints requirements-dev.txt --python .venv/bin/python requirements-dev.txt",
    ),
]

APPROVED_OPERATIONS: dict[str, list[tuple[str, str]]] = {
    "ci.yml": [
        *BASE_OPERATIONS,
        (
            "run",
            "uv venv --python 3.12.16 .tool-cache/python-rejection\nuv pip sync --require-hashes --python .tool-cache/python-rejection/bin/python requirements-rejection.txt",
        ),
        ("run", "make native-tools"),
        ("run", "make second-types"),
        ("run", "make ci"),
    ],
    "codeql.yml": [
        *BASE_OPERATIONS,
        (
            "run",
            "mkdir -p .tool-cache/codeql\ncurl --fail --location --proto '=https' --tlsv1.2 --retry 4 --retry-connrefused --retry-max-time 120 --max-time 300 --output .tool-cache/codeql/bundle.tar.zst https://github.com/github/codeql-action/releases/download/codeql-bundle-v2.27.7/codeql-bundle-python-linux64.tar.zst\nsha256sum --check --strict <<'CHECKSUM'\nb64de518545115d428d2acce0f500bf9e34e29f29f92c782863cce59e4f290e8  .tool-cache/codeql/bundle.tar.zst\nCHECKSUM\ntest \"$(wc -c < .tool-cache/codeql/bundle.tar.zst)\" -eq 111376644",
        ),
        ("uses", "github/codeql-action/init@536ab0cf61cdc964bbc218ac93b5274e7c297b2c"),
        ("uses", "github/codeql-action/analyze@536ab0cf61cdc964bbc218ac93b5274e7c297b2c"),
    ],
    "docs.yml": [
        *BASE_OPERATIONS,
        ("run", "make docs"),
        ("run", "make accessibility"),
        ("uses", UPLOAD_PAGES),
    ],
    "pre-commit.yml": [*BASE_OPERATIONS, ("run", "make native-tools"), ("run", "make hook-check")],
    "sbom.yml": [*BASE_OPERATIONS, ("run", "make native-tools"), ("run", "make sbom")],
    "scorecard.yml": [
        ("uses", HARDEN_RUNNER),
        ("uses", "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"),
        (
            "uses",
            "docker://ghcr.io/ossf/scorecard-action@sha256:7a62770a1e88f3bcaed20cbf9a57206c6531eb77653e415ca3c3c6e8d140877b",
        ),
    ],
    "security-audit.yml": [
        *BASE_OPERATIONS,
        ("run", "make native-tools"),
        ("run", "make source-audit"),
    ],
    "semgrep.yml": [("uses", HARDEN_RUNNER), ("uses", CHECKOUT), ("run", "make semgrep")],
    "dependency-review.yml": [
        ("uses", HARDEN_RUNNER),
        ("uses", CHECKOUT),
        ("uses", DEPENDENCY_REVIEW),
    ],
    "link-check.yml": [("uses", HARDEN_RUNNER), ("uses", CHECKOUT), ("run", "make link-check")],
}


@dataclass(frozen=True)
class WorkflowIssue:
    """Locate a controlled workflow-policy diagnostic.

    Parameters
    ----------
    path : str
        Fixed repository-relative input name.
    code : str
        Authored diagnostic identifier.
    exit_code : int
        Refusal (2), unavailable input (3), or invalid invocation (4).
    """

    path: str
    code: str
    exit_code: int = 2


@dataclass(frozen=True)
class WorkflowReport:
    """Retain all structural and selected-source workflow diagnoses.

    Parameters
    ----------
    reasons : tuple of WorkflowIssue
        Every observed diagnosis, without received content or absolute paths.
    """

    reasons: tuple[WorkflowIssue, ...]

    @property
    def exit_code(self) -> int:
        """Return configuration, unavailable input, refusal, then success precedence."""
        return max((x.exit_code for x in self.reasons), default=0)

    def as_dict(self) -> dict[str, object]:
        """Return the named workflow-policy report without an execution verdict."""
        return {
            "gate": "workflow_policy",
            "scope": "local_scaffold",
            "status": {0: "pass", 2: "refused", 3: "unavailable", 4: "invalid"}[self.exit_code],
            "reasons": [{"path": x.path, "code": x.code} for x in self.reasons],
        }


def _action_valid(action: str, inputs: object) -> bool:
    if not isinstance(inputs, dict):
        return False
    if action == HARDEN_RUNNER:
        return inputs == HARDEN_STEP["with"]
    if action == DEPENDENCY_REVIEW:
        return inputs == {"fail-on-severity": "low", "comment-summary-in-pr": "never"}
    if action == CHECKOUT:
        return inputs == {"persist-credentials": False, "fetch-depth": 0}
    if action == SETUP_UV:
        return (
            inputs.get("version") == "0.14.0"
            and inputs.get("python-version") == "3.13.18"
            and inputs.get("checksum") == UV_CHECKSUM
            and inputs.get("python-arch") == "x86_64"
            and inputs.get("cache-local-path") == ".tool-cache/uv-cache"
            and inputs.get("save-cache") is False
            and inputs.get("download-from-astral-mirror") is False
            and inputs.get("cache-dependency-glob")
            == "requirements-dev.txt\nrequirements-rejection.txt\npyproject.toml"
            and set(inputs)
            == {
                "version",
                "checksum",
                "python-version",
                "python-arch",
                "enable-cache",
                "cache-local-path",
                "cache-dependency-glob",
                "download-from-astral-mirror",
                "save-cache",
            }
            and inputs.get("enable-cache") is True
        )
    if action == UPLOAD_PAGES:
        return inputs == {"path": ".tool-cache/site", "retention-days": 7}
    if action == CODEQL_INIT:
        return inputs == {
            "languages": "python",
            "build-mode": "none",
            "tools": ".tool-cache/codeql/bundle.tar.zst",
            "config": "paths:\n  - tools\n  - tests",
            "ram": 4096,
            "threads": 2,
        }
    if action == CODEQL_ANALYZE:
        return inputs == {
            "upload": "never",
            "upload-database": False,
            "output": ".tool-cache/reports/codeql",
            "skip-queries": False,
            "ram": 4096,
            "threads": 2,
        }
    return False


def check_pages_job(name: str, job: object) -> list[WorkflowIssue]:
    """Admit the one documentation deployment job, exactly as selected.

    Parameters
    ----------
    name : str
        Trusted repository-relative required workflow name.
    job : object
        Received YAML job object named ``pages``.

    Returns
    -------
    list[WorkflowIssue]
        Empty only for the exact Pages deployment job of the documentation workflow.
    """
    if name != ".github/workflows/docs.yml" or job != PAGES_JOB:
        return [WorkflowIssue(name, "pages_deployment_not_selected")]
    return []


def check_platforms_job(name: str, job: object) -> list[WorkflowIssue]:
    """Admit the one job for other interpreters and processors, exactly as selected.

    Parameters
    ----------
    name : str
        Trusted repository-relative required workflow name.
    job : object
        Received YAML job object of the workflow for other platforms.

    Returns
    -------
    list[WorkflowIssue]
        Empty only for the exact matrix job.
    """
    if job != PLATFORMS_JOB:
        return [WorkflowIssue(name, "platform_tests_not_selected")]
    return []


def check_job_policy(name: str, job: object, *, aggregate: bool) -> list[WorkflowIssue]:
    """Inspect one complete job against its selected role and bounded operations.

    Parameters
    ----------
    name : str
        Trusted repository-relative required workflow name.
    job : object
        Received YAML job object.
    aggregate : bool
        Whether this is the required correctness-result aggregate.

    Returns
    -------
    list[WorkflowIssue]
        Every observed job/step/source-policy violation.
    """
    if name not in {".github/workflows/" + filename for filename in ROLES}:
        return [WorkflowIssue("workflow_policy", "workflow_name_not_selected")]
    reasons: list[WorkflowIssue] = []
    if not isinstance(job, dict):
        return [WorkflowIssue(name, "job_not_object")]
    allowed_job_keys = {
        "name",
        "runs-on",
        "timeout-minutes",
        "env",
        "steps",
        "permissions",
        "continue-on-error",
        "strategy",
        "if",
        "needs",
    }
    if set(job) - allowed_job_keys:
        reasons.append(WorkflowIssue(name, "job_fields_not_selected"))
    env = job.get("env")
    expected_env_keys = {"CI_JOB_CLASS", "CI_SOURCE_SCOPE"}
    if aggregate:
        expected_env_keys.add("VALIDATION_RESULT")
    if not isinstance(env, dict) or set(env) != expected_env_keys:
        reasons.append(WorkflowIssue(name, "job_environment_not_selected"))
    role = "aggregate" if aggregate else ROLES[Path(name).name]
    if (
        not isinstance(env, dict)
        or env.get("CI_JOB_CLASS") != role
        or env.get("CI_SOURCE_SCOPE")
        != ("required-job-results" if aggregate else "maintained-python-and-repository")
    ):
        reasons.append(WorkflowIssue(name, "job_scope_unclassified"))
    timeout = job.get("timeout-minutes")
    if type(timeout) is not int or not 1 <= timeout <= 30:
        reasons.append(WorkflowIssue(name, "job_timeout_unbounded"))
    if job.get("runs-on") != "ubuntu-24.04":
        reasons.append(WorkflowIssue(name, "runner_not_selected"))
    if "permissions" in job and job["permissions"] != {"contents": "read"}:
        reasons.append(WorkflowIssue(name, "job_permissions_not_read_only"))
    if job.get("continue-on-error", False) is not False:
        reasons.append(WorkflowIssue(name, "job_failure_hidden"))
    if "strategy" in job:
        strategy = job["strategy"]
        if not isinstance(strategy, dict) or strategy.get("fail-fast") is not False:
            reasons.append(WorkflowIssue(name, "matrix_cancels_evidence"))
        if strategy != {"fail-fast": False, "matrix": {"python-version": ["3.13.18"]}}:
            reasons.append(WorkflowIssue(name, "matrix_not_selected"))
    steps = job.get("steps")
    if not isinstance(steps, list) or not steps or len(steps) > 20:
        return [*reasons, WorkflowIssue(name, "steps_not_selected")]
    actions: list[str] = []
    operations: list[tuple[str, str]] = []
    runs: list[str] = []
    for step in steps:
        if not isinstance(step, dict):
            reasons.append(WorkflowIssue(name, "step_not_object"))
            continue
        if set(step) - {"name", "id", "uses", "with", "run", "env", "shell"}:
            reasons.append(WorkflowIssue(name, "step_fields_not_selected"))
        if "shell" in step and step["shell"] != "bash":
            reasons.append(WorkflowIssue(name, "step_shell_not_selected"))
        if any(key in step for key in ("if", "continue-on-error")):
            reasons.append(WorkflowIssue(name, "step_can_skip_required_work"))
        action = step.get("uses")
        command = step.get("run")
        if isinstance(action, str) and command is None:
            actions.append(action)
            operations.append(("uses", action))
            if action == SCORECARD:
                expected = {
                    "INPUT_RESULTS_FILE": "scorecard-results.json",
                    "INPUT_RESULTS_FORMAT": "json",
                    "INPUT_REPO_TOKEN": "$" + "{{ github.token }}",
                    "INPUT_INTERNAL_DEFAULT_TOKEN": "$" + "{{ github.token }}",
                    "INPUT_PUBLISH_RESULTS": "false",
                    "INPUT_FILE_MODE": "archive",
                    "INPUT_INTERNAL_PUBLISH_BASE_URL": "https://api.scorecard.dev",
                }
                if (
                    step.get("env") != expected
                    or Path(name).name != "scorecard.yml"
                    or "with" in step
                ):
                    reasons.append(WorkflowIssue(name, "scorecard_contract_changed"))
            elif "env" in step:
                reasons.append(WorkflowIssue(name, "action_environment_not_selected"))
            elif not _action_valid(action, step.get("with")):
                reasons.append(WorkflowIssue(name, "action_or_inputs_not_selected"))
        elif isinstance(command, str) and action is None:
            runs.append(command)
            operations.append(("run", command))
            expected_run_env = (
                {
                    "CIRCUIT_TECHNOLOGY_REJECTION_PYTHON": "$"
                    + "{{ github.workspace }}/.tool-cache/python-rejection/bin/python"
                }
                if command == "make ci"
                else None
            )
            if step.get("env") != expected_run_env or "with" in step:
                reasons.append(WorkflowIssue(name, "command_environment_not_selected"))
        else:
            reasons.append(WorkflowIssue(name, "step_operation_ambiguous"))
    if aggregate:
        if (
            job.get("needs") != ["validation"]
            or job.get("if") != "$" + "{{ always() }}"
            or operations
            != [("uses", HARDEN_RUNNER), ("run", 'test "$VALIDATION_RESULT" = success')]
            or not isinstance(env, dict)
            or env.get("VALIDATION_RESULT") != "$" + "{{ needs.validation.result }}"
        ):
            reasons.append(WorkflowIssue(name, "aggregate_can_accept_missing_work"))
    else:
        if operations != APPROVED_OPERATIONS[Path(name).name]:
            reasons.append(WorkflowIssue(name, "operation_sequence_not_selected"))
        required = {
            "ci.yml": {"make ci", "make native-tools", "make second-types"},
            "pre-commit.yml": {"make hook-check", "make native-tools"},
            "docs.yml": {"make docs", "make accessibility"},
            "security-audit.yml": {"make source-audit", "make native-tools"},
            "sbom.yml": {"make sbom", "make native-tools"},
            "codeql.yml": set(),
            "scorecard.yml": set(),
            "semgrep.yml": {"make semgrep"},
            "dependency-review.yml": set(),
            "link-check.yml": {"make link-check"},
        }[Path(name).name]
        if CHECKOUT not in actions or not required.issubset(runs):
            reasons.append(WorkflowIssue(name, "required_surface_omitted"))
        if Path(name).name == "codeql.yml" and (
            CODEQL_INIT not in actions or CODEQL_ANALYZE not in actions
        ):
            reasons.append(WorkflowIssue(name, "codeql_analysis_omitted"))
        if Path(name).name == "scorecard.yml":
            expected_if = (
                "$"
                + "{{ github.event_name == 'pull_request' || github.ref == format('refs/heads/{0}', github.event.repository.default_branch) }}"
            )
            if SCORECARD not in actions or job.get("if") != expected_if:
                reasons.append(WorkflowIssue(name, "scorecard_scope_changed"))
        elif "if" in job:
            reasons.append(WorkflowIssue(name, "required_job_can_skip"))
    return reasons
