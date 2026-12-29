"""Exercise publication wiring without network access or release creation."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from test_release_artifact_verifier import SOURCE_SHA, ReleaseFixture

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release-translation.yml"
VALIDATE_WORKFLOW = ROOT / ".github/workflows/validate.yml"


def publication_step(name: str) -> str:
    publish = WORKFLOW.read_text().split("  publish:\n", 1)[1]
    start = publish.index(f"      - name: {name}\n")
    end = publish.find("      - name: ", start + 1)
    return publish[start:] if end < 0 else publish[start:end]


def workflow_step(job: str, name: str) -> str:
    section = WORKFLOW.read_text().split(f"  {job}:\n", 1)[1]
    start = section.index(f"      - name: {name}\n")
    end = section.find("      - name: ", start + 1)
    return section[start:] if end < 0 else section[start:end]


def command(name: str) -> list[str]:
    step = publication_step(name)
    match = re.search(r"^        run: (.+)$", step, re.MULTILINE)
    if match is None:
        raise AssertionError("Publication step must be a thin helper invocation")
    argv = shlex.split(match.group(1))
    if argv[0] != "python3" or len(argv) != 2:
        raise AssertionError("Publication step must call one Python helper")
    return [sys.executable, argv[1]]


class ReleaseWorkflowTests(unittest.TestCase):
    def test_patched_python_and_setup_uv_are_selected_in_all_jobs(self) -> None:
        release = WORKFLOW.read_text()
        validate = VALIDATE_WORKFLOW.read_text()
        setup_uv_pins = {}
        for workflow, job_name, python_version in (
            (release, "verify-release-source", '"$PYTHON_VERSION"'),
            (release, "build", '"$PYTHON_VERSION"'),
            (validate, "python-maintenance", '"$PYTHON_VERSION"'),
            (validate, "python-compat", "3.11"),
        ):
            with self.subTest(job=job_name):
                remaining = workflow.split(f"\n  {job_name}:\n", 1)[1]
                job = re.split(r"^  [\w-]+:$", remaining, maxsplit=1, flags=re.MULTILINE)[0]
                verify_python = (
                    f"python .github/scripts/verify_python.py {python_version} "
                    '--selected-executable "${{ steps.setup-python.outputs.python-path }}"'
                )
                self.assertIn("check-latest: true", job)
                self.assertLess(job.index("Set up Python"), job.index("Verify selected Python"))
                self.assertIn("id: setup-python", job)
                self.assertIn(f"run: {verify_python}\n", job)
                if job_name == "verify-release-source":
                    continue

                pins = re.findall(
                    r"^      - name: Set up uv\n"
                    r"        uses: astral-sh/setup-uv@([0-9a-f]{40}) # v\d+\.\d+\.\d+$",
                    job,
                    re.MULTILINE,
                )
                self.assertEqual(len(pins), 1, "Expected one full SHA pin on the Set up uv step")
                setup_uv_pins[job_name] = pins[0]
                self.assertIn(
                    'uv sync --locked --python "${{ steps.setup-python.outputs.python-path }}"', job
                )
                self.assertIn(f"run: uv run --locked {verify_python}\n", job)
                self.assertLess(job.index("Verify selected Python"), job.index("Set up uv"))
                self.assertLess(
                    job.index("Install locked dependencies"), job.index("Verify uv project Python")
                )
        self.assertEqual(len(set(setup_uv_pins.values())), 1, setup_uv_pins)

    @unittest.skipIf(os.name == "nt", "The Actions Bash contract is exercised on Linux.")
    def test_manual_verification_guard_runs_before_checkout(self) -> None:
        workflow = WORKFLOW.read_text()
        verification = workflow.split("  verify-release-source:\n", 1)[1].split("  build:\n", 1)[0]
        guard = workflow_step(
            "verify-release-source", "Require default branch for manual verification"
        )
        self.assertIn("  workflow_dispatch:\n", workflow)
        self.assertLess(
            verification.index("Require default branch for manual verification"),
            verification.index("Check out the source commit"),
        )
        self.assertIn("if: github.event_name == 'workflow_dispatch'", guard)
        self.assertIn("SOURCE_REF: ${{ github.ref }}", guard)
        self.assertIn(
            "DEFAULT_BRANCH_REF: refs/heads/${{ github.event.repository.default_branch }}",
            guard,
        )
        script = textwrap.dedent(guard.split("        run: |\n", 1)[1])
        self.assertNotIn("${{", script)
        for source_ref, allowed in (
            ("refs/heads/master", True),
            ("refs/heads/other", False),
            ("refs/tags/peglin-ko-v1.0.0", False),
        ):
            with self.subTest(source_ref=source_ref):
                result = subprocess.run(
                    ["bash", "-e", "-o", "pipefail", "-c", script],
                    cwd=ROOT,
                    env={
                        **os.environ,
                        "SOURCE_REF": source_ref,
                        "DEFAULT_BRANCH_REF": "refs/heads/master",
                    },
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(allowed, result.returncode == 0, result.stderr)

    def test_manual_run_only_executes_shared_quality_gates(self) -> None:
        workflow = WORKFLOW.read_text()
        verification = workflow.split("  verify-release-source:\n", 1)[1].split("  build:\n", 1)[0]
        build = workflow.split("  build:\n", 1)[1].split("  publish:\n", 1)[0]
        publish = workflow.split("  publish:\n", 1)[1]
        self.assertIn(
            "if: github.event_name == 'push'",
            workflow_step(
                "verify-release-source",
                "Verify eligible pull request or administrator issue update",
            ),
        )
        self.assertIn(
            "if: github.event_name == 'push' && steps.verify.outputs.eligible != 'true'",
            workflow_step("verify-release-source", "Require an eligible tagged source"),
        )
        self.assertIn("steps.verify.outputs.eligible", verification)
        self.assertIn(
            "if: needs.verify-release-source.result == 'success' && (github.event_name == 'workflow_dispatch' || (github.event_name == 'push' && needs.verify-release-source.outputs.eligible == 'true'))",
            build,
        )
        for name in (
            "Prepare previous published translations",
            "Build release files",
            "Upload release files",
        ):
            with self.subTest(step=name):
                self.assertIn(
                    "if: github.event_name == 'push' && needs.verify-release-source.outputs.eligible == 'true'",
                    workflow_step("build", name),
                )
        self.assertIn(
            "if: github.event_name == 'push' && needs.verify-release-source.outputs.eligible == 'true' && needs.build.result == 'success'",
            publish,
        )

    def test_previous_release_is_prepared_only_for_the_read_only_tag_build(self) -> None:
        workflow = WORKFLOW.read_text()
        build = workflow.split("  build:\n", 1)[1].split("  publish:\n", 1)[0]
        prepare = workflow_step("build", "Prepare previous published translations")
        package = workflow_step("build", "Build release files")
        self.assertIn("contents: read", build)
        self.assertIn("actions: read", build)
        self.assertNotIn(": write", build)
        self.assertLess(build.index(prepare), build.index(package))
        self.assertIn("id: previous", prepare)
        self.assertIn("GH_TOKEN: ${{ github.token }}", prepare)
        self.assertIn("needs.verify-release-source.outputs.release_tag", prepare)
        self.assertIn("needs.verify-release-source.outputs.source_sha", prepare)
        self.assertIn("run: python3 .github/scripts/prepare_release_comparison.py", prepare)
        self.assertNotIn("GH_TOKEN", package)
        self.assertIn("PREVIOUS_RELEASE: ${{ steps.previous.outputs.directory }}", package)
        self.assertIn('--previous-release "$PREVIOUS_RELEASE"', package)

    def test_python_quality_gates_precede_package_validation(self) -> None:
        for workflow in (VALIDATE_WORKFLOW, WORKFLOW):
            with self.subTest(workflow=workflow.name):
                text = workflow.read_text()
                build = (
                    text.split("  build:\n", 1)[1].split("  publish:\n", 1)[0]
                    if workflow == WORKFLOW
                    else text
                )
                steps = (
                    "Install locked dependencies",
                    "Lint Python",
                    "Check Python formatting",
                    "Compile package",
                    "Run package tests",
                )
                self.assertEqual(
                    sorted(build.index(step) for step in steps),
                    [build.index(step) for step in steps],
                )
                self.assertIn("run: uv run --locked ruff check .", build)
                self.assertIn("run: uv run --locked ruff format --check .", build)
                self.assertNotIn("continue-on-error", build)

    def test_pinned_uv_is_verified_before_sync_in_both_build_paths(self) -> None:
        for workflow in (VALIDATE_WORKFLOW, WORKFLOW):
            with self.subTest(workflow=workflow.name):
                text = workflow.read_text()
                build = (
                    text.split("  build:\n", 1)[1].split("  publish:\n", 1)[0]
                    if workflow == WORKFLOW
                    else text
                )
                self.assertLess(
                    build.index("Resolve maintenance toolchains"), build.index("Set up uv")
                )
                self.assertLess(build.index("Set up uv"), build.index("Verify uv version"))
                self.assertLess(
                    build.index("Verify uv version"), build.index("Install locked dependencies")
                )
                self.assertIn("version: ${{ steps.toolchains.outputs.uv }}", build)
                self.assertIn("UV_VERSION: ${{ steps.toolchains.outputs.uv }}", build)
                self.assertIn('actual="$(uv --version)"', build)
                self.assertIn('actual_version="${actual#uv }"', build)
                self.assertIn('test "${actual_version%% *}" = "$UV_VERSION"', build)

    def test_publication_loads_only_immutable_trusted_helpers(self) -> None:
        publish = WORKFLOW.read_text().split("  publish:\n", 1)[1]
        checkout = publication_step("Load reviewed publication helpers")
        self.assertRegex(checkout, r"ref: [0-9a-f]{40}\n")
        self.assertIn("repository: PiesP/peglin-korean-revised", checkout)
        self.assertIn("path: .trusted-release", checkout)
        self.assertIn("persist-credentials: false", checkout)
        self.assertIn("sparse-checkout-cone-mode: false", checkout)
        paths = checkout.split("          sparse-checkout: |\n", 1)[1].splitlines()
        self.assertEqual(
            [
                ".github/scripts/verify_release_artifacts.py",
                ".github/scripts/publish_release.py",
            ],
            [line.strip() for line in paths],
        )
        self.assertNotIn("${{", checkout)
        self.assertNotIn("uv ", publish)
        self.assertNotIn("pip ", publish)
        self.assertNotIn("UnityPy", publish)
        self.assertNotIn("python3 - <<", publish)
        self.assertNotIn("gh release create", publish)
        self.assertIn("needs: [verify-release-source, build]", publish)
        self.assertIn(
            "needs.verify-release-source.outputs.eligible == 'true' && needs.build.result == 'success'",
            publish,
        )
        self.assertIn("contents: write", publish)
        self.assertLess(
            publish.index("Load reviewed publication helpers"),
            publish.index("Verify provenance and checksums"),
        )
        self.assertLess(
            publish.index("Verify provenance and checksums"),
            publish.index("Create release for the verified commit"),
        )
        download = publication_step("Download files built by this workflow")
        self.assertNotIn("run-id:", download)
        self.assertNotIn("repository:", download)
        self.assertIn("needs.verify-release-source.outputs.release_tag", download)

    def test_publisher_receives_verified_outputs_and_original_tag_identity(self) -> None:
        verify = publication_step("Verify provenance and checksums")
        create = publication_step("Create release for the verified commit")
        self.assertIn("id: verify", verify)
        self.assertNotIn("GH_TOKEN", verify)
        for key in ("source_sha", "release_tag"):
            self.assertIn(f"needs.verify-release-source.outputs.{key}", verify)
        for key in ("tag", "prerelease", "overlay"):
            self.assertIn(f"steps.verify.outputs.{key}", create)
        self.assertIn("needs.verify-release-source.outputs.tag_object_sha", create)
        self.assertNotIn("continue-on-error", verify + create)
        self.assertNotIn("always()", create)
        self.assertNotIn("        if:", create)

    @unittest.skipIf(os.name == "nt", "The Linux release helpers use Bash and a POSIX gh fixture.")
    def test_real_workflow_helpers_stop_on_bad_data_and_recheck_tags(self) -> None:
        for mode in (
            "valid-rc",
            "valid-stable",
            "invalid",
            "moved-tag",
            "api-failure",
            "publish-failure",
        ):
            with (
                self.subTest(mode=mode),
                tempfile.TemporaryDirectory(prefix="release workflow ") as directory,
            ):
                root = Path(directory)
                release = root / "artifacts"
                release.mkdir()
                fixture = ReleaseFixture(release, prerelease=mode != "valid-stable")
                trusted = root / ".trusted-release/.github/scripts"
                trusted.mkdir(parents=True)
                for name in ("verify_release_artifacts.py", "publish_release.py"):
                    shutil.copyfile(ROOT / ".github/scripts" / name, trusted / name)
                bin_path = root / "bin"
                bin_path.mkdir()
                gh = bin_path / "gh"
                gh.write_text(
                    f"#!{sys.executable}\n"
                    "import json, os, sys\n"
                    "with open(os.environ['CALLS'], 'a') as log: log.write(json.dumps(sys.argv[1:]) + '\\n')\n"
                    "if sys.argv[1] == 'api':\n"
                    "    if os.environ['MODE'] == 'api-failure': sys.exit(7)\n"
                    "    print('e' * 40 if os.environ['MODE'] == 'moved-tag' else 'd' * 40)\n"
                    "elif os.environ['MODE'] == 'publish-failure': sys.exit(8)\n"
                )
                gh.chmod(0o755)
                output = root / "github-output"
                calls = root / "calls.jsonl"
                env = {
                    **os.environ,
                    "PATH": str(bin_path) + os.pathsep + os.environ.get("PATH", ""),
                    "RELEASE_DIR": str(release),
                    "SOURCE_SHA": SOURCE_SHA,
                    "RELEASE_TAG": fixture.tag,
                    "TAG_OBJECT_SHA": "d" * 40,
                    "GITHUB_REPOSITORY": "PiesP/peglin-korean-revised",
                    "GITHUB_OUTPUT": str(output),
                    "CALLS": str(calls),
                    "MODE": mode,
                    "GH_TOKEN": "synthetic-unused-token",
                }
                if mode == "invalid":
                    (release / "LICENSE").write_bytes(b"corrupt")
                verify = subprocess.run(
                    command("Verify provenance and checksums"),
                    cwd=root,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if mode == "invalid":
                    self.assertNotEqual(0, verify.returncode)
                    self.assertFalse(output.exists())
                    self.assertFalse(calls.exists())
                    continue
                self.assertEqual(0, verify.returncode, verify.stderr)
                values = dict(line.split("=", 1) for line in output.read_text().splitlines())
                env.update(
                    RELEASE_TAG=values["tag"],
                    PRERELEASE=values["prerelease"],
                    OVERLAY_NAME=values["overlay"],
                )
                result = subprocess.run(
                    command("Create release for the verified commit"),
                    cwd=root,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                actual = [json.loads(line) for line in calls.read_text().splitlines()]
                if mode in {"moved-tag", "api-failure"}:
                    self.assertNotEqual(0, result.returncode)
                    self.assertEqual(1, len(actual))
                else:
                    self.assertEqual(2, len(actual))
                    self.assertEqual(["release", "create", fixture.tag], actual[1][:3])
                    self.assertEqual(mode != "valid-stable", "--prerelease" in actual[1])
                    self.assertEqual(mode == "publish-failure", result.returncode != 0)


if __name__ == "__main__":
    unittest.main()
