# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — real workflow job contracts
"""Mutate actual maintained workflow jobs through the public job-policy API."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from workflow_rules import (
    DEPENDENCY_REVIEW,
    HARDEN_RUNNER,
    WorkflowReport,
    check_job_policy,
    check_pages_job,
    check_platforms_job,
)

ROOT = Path(__file__).resolve().parents[1]


def _job(filename: str) -> dict[str, object]:
    document = yaml.safe_load((ROOT / ".github/workflows" / filename).read_text())
    job: dict[str, object] = document["jobs"]["validation"]
    return job


@pytest.mark.parametrize(
    "filename",
    [
        "ci.yml",
        "pre-commit.yml",
        "docs.yml",
        "security-audit.yml",
        "codeql.yml",
        "sbom.yml",
        "scorecard.yml",
        "semgrep.yml",
        "dependency-review.yml",
        "link-check.yml",
    ],
)
def test_actual_complete_job_roles_and_selected_actions_are_admitted(filename: str) -> None:
    """Check every real required source job rather than a hand-written minimal job."""
    assert check_job_policy(".github/workflows/" + filename, _job(filename), aggregate=False) == []


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("env", {}, "job_scope_unclassified"),
        ("env", "not-an-object", "job_environment_not_selected"),
        ("timeout-minutes", 0, "job_timeout_unbounded"),
        ("timeout-minutes", True, "job_timeout_unbounded"),
        ("timeout-minutes", 31, "job_timeout_unbounded"),
        ("runs-on", "self-hosted", "runner_not_selected"),
        ("permissions", {"contents": "write"}, "job_permissions_not_read_only"),
        ("continue-on-error", True, "job_failure_hidden"),
        ("unknown-field", True, "job_fields_not_selected"),
        ("strategy", {}, "matrix_cancels_evidence"),
        ("strategy", "bad", "matrix_not_selected"),
        ("steps", [], "steps_not_selected"),
        ("steps", "bad", "steps_not_selected"),
        ("steps", [{}] * 21, "steps_not_selected"),
        ("steps", [None], "step_not_object"),
        ("if", "false", "required_job_can_skip"),
    ],
)
def test_real_job_field_failures_are_located_without_weakening_other_controls(
    field: str,
    value: object,
    code: str,
) -> None:
    """Reject unclassified scope, privilege, hidden failure and unbounded job mutations."""
    job = _job("ci.yml")
    job[field] = value
    reasons = check_job_policy(".github/workflows/ci.yml", job, aggregate=False)
    assert code in {x.code for x in reasons}


def test_job_object_and_trusted_workflow_location_are_required() -> None:
    """Return authored errors for an unavailable job object or unselected workflow name."""
    assert (
        check_job_policy(".github/workflows/ci.yml", None, aggregate=False)[0].code
        == "job_not_object"
    )
    assert check_job_policy("another.yml", {}, aggregate=False)[0].path == "workflow_policy"


def test_one_selected_matrix_preserves_evidence_and_cannot_add_environments() -> None:
    """Admit only the selected baseline row with fail-fast disabled."""
    job = _job("docs.yml")
    job["strategy"] = {"fail-fast": False, "matrix": {"python-version": ["3.13.18"]}}
    assert check_job_policy(".github/workflows/docs.yml", job, aggregate=False) == []
    job["strategy"] = {"fail-fast": False, "matrix": {"python-version": ["3.13.18", "3.14"]}}
    assert "matrix_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/docs.yml", job, aggregate=False)
    }


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("if", "false", "step_can_skip_required_work"),
        ("continue-on-error", False, "step_fields_not_selected"),
        ("shell", "sh", "step_shell_not_selected"),
        ("run", "true", "step_operation_ambiguous"),
        ("uses", "actions/checkout@v7", "action_or_inputs_not_selected"),
        ("with", None, "action_or_inputs_not_selected"),
        ("env", {"OTHER": "value"}, "action_environment_not_selected"),
        ("unknown-field", 1, "step_fields_not_selected"),
    ],
)
def test_actual_step_admission_refuses_conditional_ambiguous_and_unselected_operations(
    field: str,
    value: object,
    code: str,
) -> None:
    """Exercise real checkout-step mutations through the complete job boundary."""
    job = _job("docs.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    step = steps[1]
    assert isinstance(step, dict)
    step[field] = value
    assert code in {
        x.code for x in check_job_policy(".github/workflows/docs.yml", job, aggregate=False)
    }


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("version", "latest"),
        ("checksum", "0" * 64),
        ("python-version", "3.12.16"),
        ("python-arch", "aarch64"),
        ("cache-local-path", "/tmp/cache"),
        ("save-cache", True),
        ("enable-cache", False),
        ("download-from-astral-mirror", True),
        ("cache-dependency-glob", "*.py"),
        ("unexpected", "input"),
    ],
)
def test_uv_tool_cache_and_interpreter_selection_cannot_drift(key: str, value: object) -> None:
    """Refuse each actual setup input independently, keeping the remaining job intact."""
    job = _job("ci.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    settings = steps[3]["with"]
    settings[key] = value
    assert "action_or_inputs_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/ci.yml", job, aggregate=False)
    }


def test_required_commands_actions_order_and_environments_are_not_replaceable() -> None:
    """Keep the real operation sequence and command-specific runtime fixture."""
    original = _job("ci.yml")
    job = copy.deepcopy(original)
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[-1]["run"] = "true"
    codes = {x.code for x in check_job_policy(".github/workflows/ci.yml", job, aggregate=False)}
    assert {"required_surface_omitted", "operation_sequence_not_selected"} <= codes
    job = copy.deepcopy(original)
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[-1]["env"] = {"CIRCUIT_TECHNOLOGY_REJECTION_PYTHON": "unknown"}
    assert "command_environment_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/ci.yml", job, aggregate=False)
    }
    job = _job("docs.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[1]["with"]["persist-credentials"] = True
    assert "action_or_inputs_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/docs.yml", job, aggregate=False)
    }


def test_real_codeql_analysis_cannot_be_dropped_or_published() -> None:
    """Retain the actual init/query execution and explicit no-upload settings."""
    job = _job("codeql.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[-1]["with"]["upload"] = "always"
    assert "action_or_inputs_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/codeql.yml", job, aggregate=False)
    }
    steps.pop()
    assert "codeql_analysis_omitted" in {
        x.code for x in check_job_policy(".github/workflows/codeql.yml", job, aggregate=False)
    }


def test_source_matched_scorecard_entrypoint_and_no_publish_contract_are_required() -> None:
    """Preserve the actual immutable image, complete inputs and supported execution context."""
    job = _job("scorecard.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[-1]["env"]["INPUT_PUBLISH_RESULTS"] = "true"
    assert "scorecard_contract_changed" in {
        x.code for x in check_job_policy(".github/workflows/scorecard.yml", job, aggregate=False)
    }
    steps.pop()
    assert "scorecard_scope_changed" in {
        x.code for x in check_job_policy(".github/workflows/scorecard.yml", job, aggregate=False)
    }


def test_actual_aggregate_refuses_missing_failed_or_hidden_required_result() -> None:
    """Require the real upstream result without constructing a fake successful producer."""
    document = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    original = document["jobs"]["gate"]
    assert check_job_policy(".github/workflows/ci.yml", original, aggregate=True) == []
    for key, value in [
        ("needs", []),
        ("if", "false"),
        ("steps", [{"run": "true"}]),
        ("env", {"CI_JOB_CLASS": "aggregate", "CI_SOURCE_SCOPE": "required-job-results"}),
    ]:
        job = copy.deepcopy(original)
        job[key] = value
        assert "aggregate_can_accept_missing_work" in {
            x.code for x in check_job_policy(".github/workflows/ci.yml", job, aggregate=True)
        }
    report = WorkflowReport(
        tuple(check_job_policy(".github/workflows/ci.yml", {"steps": []}, aggregate=False))
    )
    assert report.exit_code == 2
    assert report.as_dict()["status"] == "refused"


@pytest.mark.parametrize(
    "replacement",
    [
        "",
        "--build-constraints requirements-rejection.txt ",
        "--build-constraints /tmp/build-constraints.txt ",
    ],
)
def test_source_build_constraints_cannot_be_omitted_or_replaced(replacement: str) -> None:
    """Refuse a real bootstrap job that stops enforcing the selected build graph.

    Parameters
    ----------
    replacement : str
        Missing or alternate constraint selection in an otherwise valid job.
    """
    job = _job("ci.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    command = steps[4]["run"]
    steps[4]["run"] = command.replace("--build-constraints requirements-dev.txt ", replacement)
    assert "operation_sequence_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/ci.yml", job, aggregate=False)
    }


def _pages_job() -> dict[str, object]:
    document = yaml.safe_load((ROOT / ".github/workflows/docs.yml").read_text())
    job: dict[str, object] = document["jobs"]["pages"]
    return job


def _pages_codes(name: str, job: object) -> list[str]:
    return [x.code for x in check_pages_job(name, job)]


def test_actual_documentation_deployment_is_the_one_admitted_writing_job() -> None:
    """Admit the real Pages job only in the documentation workflow, with its exact authority."""
    assert _pages_codes(".github/workflows/docs.yml", _pages_job()) == []
    for other in ("ci.yml", "sbom.yml", "security-audit.yml"):
        assert _pages_codes(".github/workflows/" + other, _pages_job()) == [
            "pages_deployment_not_selected"
        ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("permissions", {"pages": "write", "id-token": "write", "contents": "write"}),
        ("permissions", {"pages": "write"}),
        ("permissions", "write-all"),
        ("environment", {"name": "production", "url": "https://example.invalid/"}),
        ("environment", "github-pages"),
        ("if", "always()"),
        ("if", "github.ref == 'refs/heads/main'"),
        ("needs", []),
        ("runs-on", "self-hosted"),
        ("timeout-minutes", 360),
        ("continue-on-error", True),
        ("env", {"CI_JOB_CLASS": "documentation"}),
    ],
)
def test_documentation_deployment_authority_trigger_and_runner_cannot_drift(
    field: str, value: object
) -> None:
    """Refuse each changed permission, environment, trigger, dependency or runner of the real job."""
    job = _pages_job()
    assert _pages_codes(".github/workflows/docs.yml", job) == []
    job[field] = value
    assert _pages_codes(".github/workflows/docs.yml", job) == ["pages_deployment_not_selected"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("uses", "actions/deploy-pages@" + "0" * 40),
        ("uses", "actions/deploy-pages@v5"),
        ("with", {"token": "replacement"}),
        ("run", "make docs"),
    ],
)
def test_documentation_deployment_action_pin_and_inputs_cannot_drift(
    key: str, value: object
) -> None:
    """Refuse another deployment action, a moving tag, received inputs or a repository command."""
    job = _pages_job()
    assert _pages_codes(".github/workflows/docs.yml", job) == []
    steps = job["steps"]
    assert isinstance(steps, list)
    steps[1][key] = value
    assert _pages_codes(".github/workflows/docs.yml", job) == ["pages_deployment_not_selected"]
    job = _pages_job()
    steps = job["steps"]
    assert isinstance(steps, list)
    validation_steps = _job("docs.yml")["steps"]
    assert isinstance(validation_steps, list)
    steps.insert(1, copy.deepcopy(validation_steps[1]))
    assert _pages_codes(".github/workflows/docs.yml", job) == ["pages_deployment_not_selected"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("path", "."),
        ("retention-days", 90),
        ("include-hidden-files", True),
        ("name", "replacement"),
    ],
)
def test_documentation_upload_retains_only_the_built_site(key: str, value: object) -> None:
    """Upload exactly the built site for seven days from the read-only validation job."""
    job = _job("docs.yml")
    assert check_job_policy(".github/workflows/docs.yml", job, aggregate=False) == []
    assert job.get("permissions", {"contents": "read"}) == {"contents": "read"}
    steps = job["steps"]
    assert isinstance(steps, list)
    upload = steps[-1]
    assert upload["uses"].startswith("actions/upload-pages-artifact@")
    upload["with"][key] = value
    assert "action_or_inputs_not_selected" in {
        x.code for x in check_job_policy(".github/workflows/docs.yml", job, aggregate=False)
    }


@pytest.mark.parametrize("change", ["missing", "last", "policy", "tag"])
@pytest.mark.parametrize(
    ("filename", "job_id"),
    [("ci.yml", "validation"), ("ci.yml", "gate"), ("scorecard.yml", "validation")],
)
def test_no_job_starts_without_the_selected_egress_audit(
    filename: str, job_id: str, change: str
) -> None:
    """Refuse a job whose hardening step is missing, late, differently set or not pinned.

    Parameters
    ----------
    filename : str
        Workflow file that holds the job.
    job_id : str
        Job whose first step is changed.
    change : str
        What happens to that step.
    """
    path = ".github/workflows/" + filename
    job = yaml.safe_load((ROOT / path).read_text())["jobs"][job_id]
    aggregate = job_id == "gate"
    assert check_job_policy(path, job, aggregate=aggregate) == []
    steps = job["steps"]
    assert steps[0]["uses"] == HARDEN_RUNNER
    if change == "missing":
        del steps[0]
    elif change == "last":
        steps.append(steps.pop(0))
    elif change == "policy":
        steps[0]["with"]["egress-policy"] = "off"
    else:
        steps[0]["uses"] = "step-security/harden-runner@v2"
    assert check_job_policy(path, job, aggregate=aggregate) != []


def test_documentation_deployment_keeps_its_egress_audit_first() -> None:
    """Refuse the deployment job without the hardening step."""
    job = _pages_job()
    steps = job["steps"]
    assert isinstance(steps, list)
    assert steps.pop(0)["uses"] == HARDEN_RUNNER
    assert _pages_codes(".github/workflows/docs.yml", job) == ["pages_deployment_not_selected"]


@pytest.mark.parametrize(
    ("key", "value"),
    [("fail-on-severity", "high"), ("comment-summary-in-pr", "always"), ("allow-ghsas", "GHSA-x")],
)
def test_dependency_review_inputs_cannot_be_loosened(key: str, value: str) -> None:
    """Refuse a higher threshold, a comment on the pull request or an admitted advisory.

    Parameters
    ----------
    key : str
        Input of the review action.
    value : str
        Value that the repository did not select.
    """
    path = ".github/workflows/dependency-review.yml"
    job = _job("dependency-review.yml")
    steps = job["steps"]
    assert isinstance(steps, list)
    assert steps[-1]["uses"] == DEPENDENCY_REVIEW
    steps[-1]["with"][key] = value
    assert [x.code for x in check_job_policy(path, job, aggregate=False)] == [
        "action_or_inputs_not_selected"
    ]


VALUES = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(),
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(st.text(), inner, max_size=3),
    max_leaves=8,
)
JOB = _job("ci.yml")


@given(st.sampled_from(sorted(JOB)), VALUES, st.booleans())
def test_a_job_with_any_replaced_member_ends_with_issues(
    member: str, value: object, aggregate: bool
) -> None:
    """Whatever stands in the place of a member, the check ends, and each issue names the workflow."""
    name = ".github/workflows/ci.yml"
    issues = check_job_policy(name, {**copy.deepcopy(JOB), member: value}, aggregate=aggregate)
    assert {issue.path for issue in issues} <= {name}


@given(VALUES.filter(lambda value: not isinstance(value, dict)))
def test_a_job_that_is_no_mapping_has_exactly_one_issue(job: object) -> None:
    """Nothing but a mapping is inspected further."""
    name = ".github/workflows/ci.yml"
    assert [issue.code for issue in check_job_policy(name, job, aggregate=False)] == [
        "job_not_object"
    ]


def test_the_job_for_other_platforms_is_admitted_only_as_it_stands() -> None:
    """A missing platform, another limit or another command is refused."""
    name = ".github/workflows/platforms.yml"
    job = _job("platforms.yml")
    assert check_platforms_job(name, job) == []
    steps, strategy = job["steps"], job["strategy"]
    assert isinstance(steps, list)
    assert isinstance(strategy, dict)
    fewer = {**strategy, "matrix": {"include": strategy["matrix"]["include"][:-1]}}
    for other in (
        {**job, "strategy": fewer},
        {**job, "timeout-minutes": 30},
        {**job, "steps": [*steps[:-1], {**steps[-1], "run": "true"}]},
    ):
        assert [issue.code for issue in check_platforms_job(name, other)] == [
            "platform_tests_not_selected"
        ]
