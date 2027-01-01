<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2027 Miroslav Šotek. All rights reserved.
© Code 2020–2027 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — repository foundation
-->

# Repository validation tooling

The repository-metadata command is implemented. It validates the source-selected local descriptor, exact schema bytes and actual development lock. The source-provenance command is also implemented. A selected native-file bootstrap is also implemented for development executables. Development-dependency alignment is also available. Workflow inspection, documentation inspection, inventory and preflight orchestration are implemented. Their complete integration and qualification remain in progress.

## Available commands

Run from the repository root using its selected development environment:

```bash
make metadata
make source-provenance
make docs
make licence
make native-tools
make native-tools-check
make dependencies
make structure
```

The metadata command is also directly available:

```bash
.venv/bin/python tools/check_repository_metadata.py --root . --json
```

The three fixed inputs are repository-domain.json, schemas/repository-domain.schema.json and requirements-dev.txt. Each read is bounded to one MiB. The expected project, owner, lifecycle, empty capability/claim population, qualified and planned schema names and complete toolchain/profile tuple are selected by maintained source. Supplied fields or a substituted schema cannot choose another policy. The command reads no generated capability inventory and never rewrites an input. Its finite descriptor selection is enforced by maintained source without loading a received schema or requiring a runtime schema plugin. It also checks the actual executing interpreter against the selected final Python version; a declared matching version cannot qualify a different runtime.

A planned schema name is a declaration, not registration or support. This local governance schema is not a scientific evidence format. Metadata success does not qualify the installed environment, process design kits, technology or board profiles, facilities, current trust or downstream consumers.

## Results and failures

The JSON report contains gate, scope, status and reasons. Located reasons contain authored codes and fixed repository-relative names, without echoing input contents or private paths. The same inputs produce byte-stable diagnostics.

| Exit | Meaning |
| --- | --- |
| 0 | The named complete metadata check passed |
| 2 | Supplied metadata, its limits or the actual lock is refused |
| 3 | Required input or report output is unavailable |
| 4 | Invocation or selected schema configuration is invalid |

Multiple input failures remain visible. Configuration takes precedence over availability, which takes precedence over refusal. An unavailable report destination cannot return success; output failure retains a prior configuration failure. Help is a separate informational operation and does not validate metadata.

The metadata, source-provenance, workflow and native-bootstrap APIs reject
NUL-containing or invalid UTF-8 root names with the fixed invalid_root
invocation diagnosis and exit 4. The native bootstrap report distinguishes
refused, unavailable and invalid outcomes consistently with its exit code,
so a missing native input retains its unavailable classification through
the preflight boundary.

The make docs and make licence targets invoke actual strict documentation rendering and native REUSE checking. Their scopes do not substitute for the remaining project-owned controls or complete foundation acceptance.

## Source provenance

The source-provenance API and command inspect the actual caller-selected public source tree. They check native seven-field headers, Markdown comment wrapping, the project notice, one consistent enclosing-file licence declaration and exact JSON sidecars. JSON parsing rejects duplicate members, nonfinite constants and invalid Unicode while preserving finite large numbers and nested component licences. Each JSON sidecar needs both canonical copyright records exactly once; additional distinct publisher notices remain unchanged. The end year of a notice is any year from 2026 to the current one in UTC; both of its lines, and both records of a sidecar, carry the same year.

Source selects the exact original licence texts, branding and REUSE recipe. An alternative annotation cannot qualify changed original bytes. Other source formats need an explicit maintained policy; unknown formats, links, missing originals and unsupported attribution refuse. This initial source cohort has a 512-entry limit and a four-MiB limit per regular source. Fixed cache/build directories and ignored private documentation are outside this named cohort. Actual Git-index/private-publication inspection, complete required-tree checks, installed dependency provenance and native REUSE are separate gates. No metadata, inventory or domain acceptance is implied.

Run make source-provenance or:

```bash
.venv/bin/python tools/check_source_provenance.py --root . --json
```

Its report uses the same gate/scope/status/reasons structure and 4>3>2>0 precedence described above, with gate source_provenance. It never writes source inputs and retains all located diagnoses in deterministic order. It has no native subprocess or network fallback.

## Rejection-test runtime

The dedicated metadata tests exercise a genuinely different Python interpreter as well as the selected tooling interpreter. Provide python3.12 with coverage, or set CIRCUIT_TECHNOLOGY_REJECTION_PYTHON to its actual executable. Absence or an incorrectly selected interpreter fails this test; it is never skipped. This is a test fixture for environment refusal, not a supported replacement for the selected tooling runtime. Native source-provenance tests use the complete actual maintained source cohort and public file/API/CLI boundaries.

## Structure of the tools

`make structure` compares the tools with their own statements. The preflight runs each of its four parts:

- `make import-layers` reads every import of `tools`, late ones included, with import-linter. `pyproject.toml` lists the
  modules in one order, and a module may import only the modules below it, so no two can import each other in a circle. A
  module without its line is refused.
- `make declared-dependencies` compares the imports of `tools` and `tests` with `requirements-dev.in`, with deptry. It
  refuses a package that is imported and not declared, and a declared package that nothing imports. `pyproject.toml` lists
  the packages that are used without an import, by the way they are used.
- `make documented-signatures` compares the arguments, return values and yielded values in the docstrings of `tools` and
  `tests` with the names, the order and the types of the signatures, with pydoclint. A docstring of one line, without
  sections, is not compared.
- `make dead-code` refuses an unused import, an argument that its function ignores and a statement that nothing reaches,
  with vulture. It then lists every name of `tools` that no tool uses. That list is for reading and refuses nothing; the
  security audit workflow prints it.

Each listed name was read and has a use that the list cannot see:

| Names | Module | Use |
|---|---|---|
| `on_files`, `on_post_template`, `on_post_build` | `documentation_hooks` | MkDocs calls them |
| `handle_starttag`, `handle_endtag`, `handle_data` | `documentation_html` | the HTML parser of Python calls them |
| `remote`, `unloaded`, `violations` | `check_accessibility` | keys of a report, read as text |
| `file_sha256`, `installed_metadata_sha256`, `console_scripts` | `check_dependency_alignment` | keys of the receipt, read as text |
| `profile` | `preflight` | an option of the command with a single value |
| `references` | `technology_schemas` | a test compares it with the references of each schema |

Ruff also refuses a function whose cyclomatic complexity is above 36. This is the highest value in the present source; a
test refuses a higher ceiling, so the ceiling falls with the source.

## Order and warnings of a test run

pytest-randomly shuffles the tests of every run. `make test-ci` takes the seed from the current commit and shows it in its
command, so a run of the same commit on another computer has the same order. `make test-ci TEST_SEED=7` chooses another
order. A direct run of pytest takes a new seed each time and names it in its first lines; `--randomly-seed=NUMBER` repeats
that order.

A warning fails the test that causes it, for example a deprecated call or a file that stays open.

## Local commit hooks

The hooks also check the maintained texts: British spelling and common misspellings with typos, Markdown with rumdl, the house
style of the prose with Vale, YAML with yamllint, the layout of TOML files with taplo, and the subject of a commit message with
conventional-pre-commit. Their settings are in `pyproject.toml`, `.yamllint.yaml`, `.taplo.toml` and `.vale.ini`; the
versions come from the development lock, and that of Vale from the native tool receipt. taplo 0.9.3 is its newest release on the Python package index.

The local pre-commit configuration runs native Ruff and NumPy docstrings, format checking, strict mypy, the metadata and source-provenance commands, REUSE and strict API documentation. It also runs native Bandit on maintained tooling and Gitleaks on the actual staged source. These checks cover the named current source surfaces; they do not qualify absent project controls, hosted automation or domain results.

## Hosted wire schemas

`tools/technology_schemas.py` holds one table, `SCHEMA_TABLE`, of every schema this repository byte-hosts and every vendor copy those schemas may refer to: its path, its SHA-256 and the ids its `$ref` targets may name. Each file is checked against its pin before use and must carry `urn:gotm:schema:<id>` as its `$id`; the offline registry holds exactly the table's resources under those ids, so no reference is fetched. The vendor copies of the CIRCUIT-CORE envelope, entity-reference, design-view and operation-profile schemas are taken from CIRCUIT-CORE tree `094982f4499c`, and the vendor copy of the EVIDENCE-MANIFEST-TOOLKIT manifest schema is taken from the toolkit's main `079b476`. The hosted schemas are:

- `circuit_technology.technology_profile.v1`, the declarative profile of a semiconductor process design kit, FPGA board, commercial neuromorphic device or virtual platform: identity, kind, capability generation, transfer policy reference, explicit allowlist of supported operation kinds, process-design-kit collateral, memory and non-volatile macros with optional self-test or analogue conductance envelopes, deployment target facts (fixed-point widths and separate bipolar encodings), on-chip plasticity capability reusing the design view's fixed-point number format, foundry errata status and scoped invalidation domains, measured-silicon references and an optional radiation environment profile. Whenever `tech_lef_ref` is present, the verifier pin-checks it before any other collateral and refuses the whole profile on failure.
- `circuit_technology.facility_readiness_record.v1`, the declarative readiness record for physical laboratory, bench or cleanroom premises: facility identity and kind, mixed-laboratory component kinds, readiness status, validity window, typed safety and environmental conditions with per-condition operation scopes referencing the vendored operation profile's `operation_kind`, calibration deadlines and signed-decimal SI threshold bounds, local observation references, maintenance and consumables references, contamination compatibility reference, operator confirmation approval reference and validity and emergency-response policy reference.
- `circuit_technology.leaf_cell_binding_map.v1`, the per-target mapping of abstract platform leaf primitives onto concrete target cells without preprocessor ifdefs: target `technology_kind` referencing the hosted technology profile, technology profile reference, required prototyping board profile reference on `fpga_board` targets, pinned symmetric binding filelist, four disjoint proof classes (`l_digital`, `l_clocking`, `l_cdc`, `l_physical`), the six required core leaf families, conditional PLL interfaces, `dont_touch` preservation for triple-modular redundancy and picosecond PVT metastability parameters for data and reset synchronisers.
- `circuit_technology.prototyping_board_profile.v1`, the declarative profile of one FPGA prototyping board module: `technology_kind` pinned to `fpga_board` by reference to the technology profile, technology profile and data-handling profile references, evidence class (`virtual`, `built`, `physical` or `cloud_supported`), FPGA part and count, per-FPGA resources, clocks with their PLL, MMCM or CCC outputs nested under the clock they derive from, the pin map's constraints file by source entry, pinned synthesis and place-and-route flows admitted only with an operation profile, the fixed fit rule (at most 70 % of every resource, routed worst negative slack above 0 ns, no unwaived DRC violation) and every local and network load, configuration and debug interface. A physical board requires the owner's board confirmation and states its pre-use guard and probe requirements; a `cloud_supported` board carries a cloud module that is designed only or approved for rental with its approval and that requires a pre-upload transfer record; the `aws_ec2_f2` module class is cloud-supported with 1, 2 or 8 FPGAs and its HBM.

Validate one record file against one hosted schema:

```bash
.venv/bin/python tools/technology_schemas.py circuit_technology.technology_profile.v1 profile.json
```

The command prints one canonical JSON object and exits 0 for a valid record, 1 for an invalid one, 2 for a usage error (an unknown or vendor schema id included) and 3 when a pinned schema is missing, altered or misnamed. It has no help option, and it reads at most one byte beyond the 4 MiB bound. A parse failure or a bound overrun (4 MiB, nesting depth 64, the IEEE 754 safe integer range, binary64 numbers, lone surrogates, duplicate member names) is one issue at the root; a schema failure names its keyword and its keyword path through the pinned schemas. A pattern ends where the text ends, also in the copied manifest schema, which writes that end as `$`: a digest or a length with a line feed behind it is refused. No interpreter or library text reaches the caller, and no input makes validation raise.

Each hosted schema's golden witnesses are in `tests/fixtures/<id>.golden_cases.json`, each case with the exact issues it yields: 8 admitted forms and 50 refusals for the technology profile, 8 admitted forms and 35 refusals for the facility readiness record, 4 admitted forms and 42 refusals for the leaf-cell binding map, and 5 admitted forms and 61 refusals for the prototyping board profile. The validator is development tooling until a runtime package is designed for the CIRCUIT repositories; a consumer resolves a schema by pinned bytes, keeping a copy that names its digest and this repository's commit.

How a board profile projects onto the toolkit's target descriptor, and the guard on that mapping, is in
[the target-descriptor projection](target-descriptor-projection.md).

A valid record is structurally admissible only: whether its references resolve, its authority holds, its technology LEF verification succeeds first and its domain rules hold is decided by the owning repository's domain checks.

::: technology_schemas

## Native metadata API

::: check_repository_metadata

## Native source-provenance API

::: check_source_provenance

## Selected native tool files

The native-tools target downloads exact official Linux x86-64 Actionlint, Gitleaks and Vale archives, and the osv-scanner executable with its licence from the release commit, into the repository cache, checks their selected digests, then installs only their named executable and original licence files. The Python bootstrap itself makes no network requests and executes no binary. Its selected receipt and expected sizes/hashes are maintained source; a received receipt cannot select a new policy. Existing changed files and any linked path refuse instead of being overwritten. Default native-tools-check is read-only. Archive file identity is separate from reproducible-build, audit findings or hosted qualification.

The local commit hook verifies selected native file identity before the native Gitleaks hook uses the repository-local executable. The original upstream licence texts (MIT for Actionlint, Gitleaks and Vale, Apache-2.0 for osv-scanner) are retained next to their installed files. Exact source references and artefact digests are in native-tool-provenance.json. Run make native-tools before the first hook/test invocation in a new checkout; the tool-specific tests use the actual downloaded archives and execute the installed version commands. Missing inputs fail instead of being skipped.

The installer report uses gate native_tools and scope selected_native_files, with operation install or verify, status and all authored reasons. It follows the documented 4>3>2>0 exit precedence. Installation may create missing selected files; it preserves every existing file and reports output failures. Verification writes nothing. Neither operation asserts numerical, hardware, security-audit or hosted CI acceptance.

::: bootstrap_native_tools

## Advisory audits of the locks

make dependency-audits runs pip-audit on each hash-locked requirement file, then osv-scanner on the same files against
the OSV database. The Make target verifies the scanner's file identity first. The scanner reads no ignore list: its
configuration is replaced by an empty one, and transitive resolution is off because the locks are complete. A known
vulnerability, a file without a readable requirement and a service it cannot reach all fail the target. A single line
that it cannot read it would skip; pip-audit, which reads the same file first, refuses such a line.

## Development dependency alignment

Development installation uses requirements-dev.txt both as the runtime lock and as isolated build constraints. This selects the hash-locked poetry-core backend for REUSE source builds. An isolated build with an incorrect backend artefact hash must refuse, even if the backend version matches. Cached installation and a fresh source build remain distinct evidence; neither proves bit-for-bit reproducibility of every installed payload.

Run make dependencies or .venv/bin/python tools/check_dependency_alignment.py --root . --json. The check first selects dependency-provenance.json by a digest in maintained source. That receipt records all 37 direct development inputs, the complete 118-package reachable graph, original artefact identifiers and hashes, original installed METADATA digests, raw requirements, active extras and licence declarations. Each selected original artefact hash occurs in its package's actual lock block. The selected graph's active version requirements and extras closure were evaluated independently of the runtime checker. REUSE's entry records its published wheel and the metadata installed from it. There are no domain runtime dependencies.

The command compares selected direct/hash locks, rejection-test lock, hooks, Make configuration, Python settings, native provenance and workflow inputs with maintained digests. It checks the actual executing interpreter, requires a virtual environment, compares every installed METADATA file, refuses unselected distribution metadata and requires the selected console files to exist and be executable. It also runs the read-only native-file verifier. Each input read is bounded to two MiB; the actual site-directory scan is bounded to 4096 entries. Source and metadata links, missing inputs and unsupported changes refuse with located fixed diagnostics. Received metadata cannot choose another path, policy, executable or error message.

Its report uses gate dependency_alignment and scope selected_tooling_inputs_and_installed_metadata, with the same 4>3>2>0 precedence. It performs no installation, network request or subprocess. Matching installed metadata does not prove every installed payload byte or command behaviour. This check does not grant vulnerability, hosted workflow, numerical or whole-foundation qualification. The workflow files and remaining workflow commands are still being integrated. The dedicated tests install the actual lock offline through uv into a disposable hard-linked environment, run uv's independent graph check, and exercise real API/CLI/file/environment refusals.

::: check_dependency_alignment

## Source and rendered documentation

The documentation hook and make docs first inspect the selected renderer configuration and publication metadata, then run the actual strict native MkDocs build. Only a successful build proceeds to .venv/bin/python tools/check_documentation.py --root . --json. A renderer failure stops the Make/hook chain. The configuration-only CLI operation reports its separate selected_documentation_configuration scope and does not inspect HTML. The full inspection API itself is read-only: it checks the existing native artefact against source and reports builder_execution_attested as false. A direct inspection result cannot attest who produced an artefact or whether a build command ran.

The initial-scaffold policy selects the renderer configuration and publication metadata, inspects all root Markdown pages and public documentation, and verifies actual generated pages, visible content, source headings, API references, local links, anchors and assets. Known private identifiers, private paths, visible attribution headers, unsupported release/install commands, status badges and DOI claims refuse. Native comments retain the original source headers. Local link targets stay within their source or rendered tree; private paths and links refuse. External URLs are parsed but not fetched or qualified. Each input is bounded to two MiB, and the combined inspected Markdown/HTML cohort to sixteen MiB; source and rendered trees have explicit entry limits. No domain capability, hosted status or publication authority follows from documentation inspection.

The public API returns fixed located diagnostics with the same 4>3>2>0 precedence. It never dynamically imports an API target or runs a builder. Actual Python API rendering remains with the configured native MkDocs/mkdocstrings builder.

For every documented module, inspection parses its actual bounded Python source without importing it. Every public top-level function or class and every public method or property defined directly on those classes must have its own native HTML target. Private definitions and imported aliases are outside this definition inventory. A module heading and valid remaining links cannot qualify missing public targets. Changed public names need a fresh native build; invalid or unavailable source cannot inherit an older artefact. This verifies API presence and navigation, alongside the documented source contract and behavioural tests; it does not prove that prose is semantically correct.

::: check_documentation

::: documentation_html

::: documentation_policy

The native renderer includes the original contribution, conduct, governance,
contributor, support, security and validation policies through its fixed file
hook. These are the root source files, without generated Markdown copies. The
selected hook is checked before the build; unavailable or linked policies and
colliding routes stop the renderer. Final inspection requires the actual policy
HTML and compares its headings and visible content with the original source,
so stale or missing policy pages cannot inherit a passing source inspection.

::: documentation_hooks

## Accessibility of the documentation

make accessibility builds the documentation and checks every page against WCAG 2.0, 2.1 and 2.2 at the levels A and AA. Google
Chrome opens each page of a temporary copy, with every host name unresolvable, and axe-core 4.14.1 judges the rendered page.
A violation of any impact is refused, and so is a page that asks for a remote resource or whose own files do not load. The
documentation workflow runs this check before it publishes. Automatic rules find only part of the possible barriers, so a
pass is not a statement of conformance.

The check found the present faults of the theme, and the hook corrects them: the contrast of the footer and of highlighted
code, links that only their colour marked, and code blocks that needed scrolling. The pages load no remote font. The hook
also writes `llms.txt`, a plain index of the pages with their published addresses.

::: check_accessibility

::: command_runner

## Development container

`.devcontainer/devcontainer.json` names the Ubuntu 24.04 base image for development containers by digest and gives every
command the settings of the workflows. `.devcontainer/setup.sh` installs the uv release of the workflows, after comparing
its digest, and runs their commands: both locked Python environments and the native tools. A test keeps the two equal. The
image holds no browser, so make accessibility and the tests of that check need a computer with Google Chrome.

## Changelog fragments

A change that a user can notice adds one file to `changelog.d`; its README gives the form. A commit hook refuses a file with
another name or type, and the source check one without a header or a text. make changelog compiles the files into
`CHANGELOG.md` for a release.

## Capability inventory

Run make inventory, or invoke the read-only default:

```bash
.venv/bin/python tools/check_repository_inventory.py --root . --mode verify --json
```

Generate to an exclusive new caller-chosen output:

```bash
.venv/bin/python tools/check_repository_inventory.py --root . --mode generate --output NEW_OUTPUT_PATH --json
```

Generation first validates the actual selected metadata inputs. It creates exactly the repository identity, lifecycle state, empty capabilities/claims/qualified schema arrays and raw descriptor digest. It needs neither a previous inventory nor a complete required tree. A planned schema name does not become qualified. The output has no self-digest, and its attribution sidecar is authored separately. Publication uses a same-directory temporary regular file and an exclusive hard link; existing files, directories and links are preserved. This is atomic exclusive creation, without a durability or concurrent-source-snapshot guarantee.

Verification independently checks the received inventory against actual metadata and source-selected policy. It checks all 72 required paths, actual file kinds, a bounded public source cohort, forbidden actual state, links, unexpected/generated material, source-size limits and actual native Git root/branch/remotes/index/private-ignore behaviour. Exact source-selected ignore, file-attribute and update configuration complements the finite native probes; a filename-specific private exception cannot select a weaker policy. The published repository accepts main, including an unborn main, or a detached HEAD as in a hosted pull-request checkout; any other named branch is refused. It accepts no remote, or exactly one remote named origin at its canonical public remote, <https://github.com/anulum/circuit-technology>, with or without the .git suffix; any other remote, URL or second remote is refused. Cache contents and ignored private documentation are outside the source cohort, after their enclosing paths are checked for links. Git must be available at /usr/bin/git on the selected Linux tooling platform. This does not qualify Git's build, history, remote transport or hosted settings.

Each source is limited to four MiB and the inspected tree to 512 entries. Git queries have finite direct-child deadlines and a one-MiB completed-output limit. Source identity, attribution, rendered documentation, dependency alignment and domain acceptance remain separate checks. Generated diagnostics use the documented 4>3>2>0 meanings, with distinct generation and verification scopes.

::: check_repository_inventory

::: repository_policy

::: repository_tree

::: repository_git

## Preflight orchestration

The full command is intended for CI or an explicitly reserved pre-push environment:

```bash
.venv/bin/python tools/preflight.py --root . --profile local-scaffold --json
```

Focused diagnosis runs only maintained named checks:

```bash
.venv/bin/python tools/preflight.py --root . --only repository-metadata --json
```

Every omitted check remains not_run, so focused diagnosis refuses complete preflight acceptance even when its selected child passes. The first actual failure stops further launches and retains every required successor. No received artefact chooses a program, argument vector or more permissive policy. JSON guards must return matching gate/status/reasons and exit semantics; native tools retain their actual exit. Child output is kept in temporary cache files and not echoed to callers, with one exception: when the tests are red, the report names the failed and broken tests, or the files without complete coverage, at most forty. It repeats nothing that a test wrote. Completed output has a one-MiB limit per stream; this is not a live output-volume or system-wide resource ceiling. Direct children have finite deadlines and are reaped; descendant ownership remains with each launched tool.

The maintained chain includes the seven repository controls, native file identity, lint/format/strict types, the four structure checks of the tools, REUSE, strict native documentation, Bandit, Gitleaks, Actionlint, offline Zizmor, both hash-locked vulnerability audits, the installed-environment CycloneDX inventory and infrastructure tests. The secret scanner receives a temporary projection of the source-selected public files, excluding private docs and caches; its actual findings remain blocking. The two Python locks are audited in full without resolution or production-only filtering. The software inventories describe the actual installed tooling environment through CycloneDX and the native REUSE source cohort through SPDX, including actual source checksums and declared licences. Both source scanners consume a temporary projection containing only source-selected public inputs, so private documentation is excluded independently of native Git ignore handling. The source-spdx auxiliary command writes only its fixed cache artefact, refuses linked outputs and reports only this native source-inventory operation. The source SPDX excludes attribution sidecars, licence texts and the REUSE annotation recipe; it does not claim to inventory those ancillary bytes. Package source-artefact hashes and licence provenance are separately retained in dependency-provenance.json. No runtime distribution or empty package build is fabricated.

Make ci invokes the full preflight; make hook-check invokes the real configured hooks; make source-audit runs named source/workflow/native/static/lock checks; make sbom generates the actual environment CycloneDX inventory and source SPDX inventory. These commands do not establish hosted execution, all-file SBOM coverage, independent review or domain qualification.

::: preflight

Run a single named check as its own scoped operation with .venv/bin/python tools/preflight_checks.py --root . --check repository-metadata --json. Its single_named_infrastructure_check scope can pass only that command and never clears the full preflight.

::: preflight_checks

## Runner egress, code rules, dependency changes and external links

Every job starts with Harden-Runner in audit mode. It records the job's outbound connections and blocks none; a list of
admitted endpoints can follow from those records. The dependency review compares the dependencies of a pull request with
its base and fails at an advisory of any severity.

The test run checks every call, result and assignment in the tools against its annotation with Typeguard; a value of
another type fails the test. Property tests with Hypothesis give the readers of workflows and pages, and the rules for
jobs, generated input: what a writer emits comes back unchanged, and no input ends in an exception.

The workflow for other platforms runs the tests that hold everywhere on Python 3.14.11 and 3.15.3 and, on an ARM
processor, on Python 3.13.18. The other tests start the tools, which admit Python 3.13.18 alone, read the built site or
need a program for x86-64. In a fresh checkout `make platform-environment PLATFORM_PYTHON=VERSION` and
`make test-platform` do the same. The development environment stays at Python 3.13.18 on x86-64.

make second-types checks the types of the tools and the tests with Pyright 1.1.414, beside mypy. The npm archive is
verified by digest, the settings stand in `pyproject.toml`. A comment of the form that mypy obeys has no effect on it, and a
local code rule refuses every comment that Pyright itself would obey. It needs Node.js on the path, so neither the preflight nor
the setup of the development container runs it; the hosted correctness run has it as a step of its own.

make semgrep runs the local rules of `.semgrep.yml`: no shell subprocess, no eval or exec, no unsafe YAML load, no
pickle, no racy temporary name, no os.system and, outside the tests, no JSON writer that would accept NaN or
Infinity. It first tests every rule on a planted violation, then requires no
finding in any tracked Python file, and that Semgrep scanned each of them. Semgrep 1.190.0 runs in its container, selected
by digest, without network, with a read-only file system and read-only inputs. It needs Docker, so it is not part of the
preflight.

make link-check checks every web link of the tracked Markdown with lychee 0.24.2 and `lychee.toml`. The archive and the
executable are verified by digest. A workflow runs it weekly and on request, never on a push, so the outage of a foreign
site cannot block a change. Local links and anchors are checked offline on every change by the documentation check.
An ORCID link is checked at ORCID's public interface, which answers 200 for a record that exists and 404 for one that
does not; the page of the record answers some automated checkers with 403.

## Workflow policy API

::: check_workflow_policy

::: workflow_rules

::: workflow_yaml
