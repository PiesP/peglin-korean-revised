"""Synthetic I2 inputs exercise the real private ZIP packer and CLI."""

from __future__ import annotations

import hashlib
import io
import json
import os
import stat
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from peglin_l10n.cli import main
from peglin_l10n.extract import InstallationData, Language, ParsedTable, Term
from peglin_l10n.fingerprints import source_fingerprint
from peglin_l10n.local_candidate import build_local_candidate
from peglin_l10n.source_lock import (
    DEFAULT_PLUGIN_SOURCE_INPUTS,
    plugin_source_inputs_sha256,
    sha256_file,
    validate_runtime_provenance,
)

PACKAGE_PLUGIN = "BepInEx/plugins/PeglinKoreanRevised/"
PRIVATE_INPUT = "synthetic-private-input"


@unittest.skipUnless(os.name == "posix", "private archive requires POSIX file permissions")
class LocalCandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        root = Path(scratch.name)
        self.project = root / "checkout"
        self.game = root / "steamapps" / "common" / "Peglin"
        self.output = root / "private-results"
        self.output.mkdir(mode=0o700)
        self.edits = root / f"{PRIVATE_INPUT}.json"

        self.assets = self.game / "Peglin_Data" / "resources.assets"
        self.assembly = self.assets.parent / "Managed" / "Assembly-CSharp.dll"
        self.assembly.parent.mkdir(parents=True)
        self.assets.write_bytes(b"synthetic asset bytes")
        self.assembly.write_bytes(b"synthetic assembly bytes")
        self.appmanifest = self.game.parent.parent / "appmanifest_1296610.acf"
        self.appmanifest.write_text('"buildid" "12345"', encoding="utf-8")

        self.runtime = self.project / "runtime" / "PeglinKoreanRevised.dll"
        self.runtime.parent.mkdir(parents=True)
        self.runtime.write_bytes(b"synthetic retained plugin bytes")
        for name in DEFAULT_PLUGIN_SOURCE_INPUTS:
            path = self.project / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("synthetic compile input", encoding="utf-8")
        (self.project / "plugin" / "PeglinKoreanRevised.csproj").write_text(
            "<Project><PropertyGroup><Version>0.1.2</Version></PropertyGroup></Project>",
            encoding="utf-8",
        )
        (self.project / "plugin" / "Plugin.cs").write_text(
            '[BepInPlugin("fixture.plugin", "Fixture Plugin", "0.1.2")]',
            encoding="utf-8",
        )
        for name in ("LICENSE", "TRANSLATION-NOTICE.txt"):
            (self.project / name).write_text(f"fixture {name}", encoding="utf-8")

        self.terms = (
            Term("Damage", 0, ("Fixture damage {0}", "기존 피해 {0}", " fixture notes"), b"", "x"),
            Term("Style", 0, ("<b><i>Fixture</i></b>", "", ""), b"", ""),
            Term("Kept", 0, ("Fixture retained", "그대로 유지하는 시험 문구", ""), b"", ""),
            Term("Unlocked", 0, ("Fixture outside lock", "미포함", ""), b"", ""),
        )
        table = ParsedTable(
            self.terms,
            (
                Language("English", "en", 0),
                Language("Korean", "ko", 0),
                Language("Dev Notes", "", 0),
            ),
            0,
            0,
            0,
        )
        self.data = InstallationData(
            self.game,
            self.assets,
            "12345",
            "fixture Unity",
            sha256_file(self.assets),
            "fixture",
            table,
        )
        self.lock = {
            "schemaVersion": 1,
            "kind": "peglin-korean-source-lock",
            "game": "Peglin",
            "language": "ko",
            "steamAppId": "1296610",
            "steamBuildId": "12345",
            "unityVersion": "fixture Unity",
            "resourcesAssetsSha256": self.data.asset_sha256,
            "assemblyCSharpSha256": sha256_file(self.assembly),
            "sourceRowCount": 4,
            "translationCount": 3,
            "runtime": {
                "path": "runtime/PeglinKoreanRevised.dll",
                "sha256": sha256_file(self.runtime),
                "pluginVersion": "0.1.2",
                "sourceInputsSha256": plugin_source_inputs_sha256(self.project),
            },
            "terms": {
                term.key: {
                    "category": "General",
                    "file": "general.csv",
                    "sourceFingerprint": self.fingerprint(term),
                    "protectedTokens": tokens,
                }
                for term, tokens in zip(self.terms, (["{0}"], ["<b>", "<i>", "</i>", "</b>"], []))
            },
        }
        self.lock_path = self.project / "translation" / "source-lock.json"
        self.lock_path.parent.mkdir()
        self.save_lock()
        self.write_edits(Damage="수정 피해 {0}")
        self.archive = (
            self.output / f"PeglinKoreanRevised-local-12345-{self.data.asset_sha256[:8]}.zip"
        )
        installation = patch(
            "peglin_l10n.local_candidate.load_installation", return_value=self.data
        )
        self.installation = installation.start()
        self.addCleanup(installation.stop)

    @staticmethod
    def fingerprint(term: Term) -> str:
        return source_fingerprint(
            {
                "Term": term.key,
                "English": term.translations[0],
                "DevNotes": term.translations[2],
                "I2Description": term.description,
            }
        )

    def save_lock(self) -> None:
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")

    def write_edits(self, **translations: str) -> None:
        fingerprints = {term.key: self.fingerprint(term) for term in self.terms}
        self.edits.write_text(
            json.dumps(
                {
                    term: {
                        "translation": translation,
                        "sourceFingerprint": fingerprints.get(term, "0" * 64),
                    }
                    for term, translation in translations.items()
                }
            ),
            encoding="utf-8",
        )

    def build(self, output: Path | None = None, edits: Path | None = None) -> Path | None:
        return build_local_candidate(
            self.game, edits or self.edits, output or self.output, self.project
        )

    def run_cli(self, *extra_arguments: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch("peglin_l10n.cli.PROJECT_ROOT", self.project),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                code = main(
                    [
                        "build-local-candidate",
                        "--game-root",
                        str(self.game),
                        "--edits",
                        str(self.edits),
                        "--output-dir",
                        str(self.output),
                        *extra_arguments,
                    ]
                )
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_writes_deterministic_private_install_archive(self) -> None:
        official = self.terms[2].translations[1]
        self.write_edits(Style="<b><i>강조</i></b>", Kept=official, Damage="수정 피해 {0}")
        game_files = {path: path.read_bytes() for path in self.game.rglob("*") if path.is_file()}
        code, stdout, stderr = self.run_cli()
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn(self.archive.name, stdout)
        self.assertNotIn(str(self.output), stdout)
        self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o600)
        first = self.archive.read_bytes()
        self.write_edits(Damage="수정 피해 {0}", Kept=official, Style="<b><i>강조</i></b>")
        prior_umask = os.umask(0o077)
        try:
            self.assertEqual(self.build(), self.archive)
        finally:
            os.umask(prior_umask)
        self.assertEqual(self.archive.read_bytes(), first)
        self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o600)
        self.assertEqual(list(self.output.iterdir()), [self.archive])
        self.assertEqual(list(self.project.joinpath("translation").iterdir()), [self.lock_path])
        self.assertEqual(
            {path: path.read_bytes() for path in self.game.rglob("*") if path.is_file()}, game_files
        )
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {
                    "LICENSE",
                    "TRANSLATION-NOTICE.txt",
                    "README.md",
                    PACKAGE_PLUGIN + "PeglinKoreanRevised.dll",
                    PACKAGE_PLUGIN + "manifest.json",
                    PACKAGE_PLUGIN + "overlay.json",
                },
            )
            readme = archive.read("README.md").decode("utf-8")
            self.assertIn("Private local draft", readme)
            self.assertIn("공유하거나 배포하지 마세요", readme)
            self.assertIn("수록 항목은 총 2개", readme)
            self.assertNotIn("모두 수록", readme)
            self.assertNotIn("/releases/download/", readme)
            overlay_bytes = archive.read(PACKAGE_PLUGIN + "overlay.json")
            overlay = json.loads(overlay_bytes)
            manifest = json.loads(archive.read(PACKAGE_PLUGIN + "manifest.json"))
            self.assertEqual(overlay["source"], manifest["source"])
            self.assertEqual(overlay["status"], manifest["status"])
            self.assertEqual(manifest["status"], "draft")
            self.assertEqual(manifest["translationCount"], 2)
            self.assertEqual(
                manifest["runtime"]["assemblyCSharpSha256"], sha256_file(self.assembly)
            )
            self.assertEqual(
                manifest["files"][PACKAGE_PLUGIN + "overlay.json"],
                hashlib.sha256(overlay_bytes).hexdigest(),
            )
            self.assertEqual(
                manifest["files"][PACKAGE_PLUGIN + "PeglinKoreanRevised.dll"],
                self.lock["runtime"]["sha256"],
            )
            self.assertEqual(
                archive.read(PACKAGE_PLUGIN + "PeglinKoreanRevised.dll"),
                self.runtime.read_bytes(),
            )
            self.assertEqual(
                overlay["terms"],
                {
                    key: {
                        "status": "draft",
                        "translation": translation,
                        "sourceFingerprint": self.lock["terms"][key]["sourceFingerprint"],
                    }
                    for key, translation in {
                        "Damage": "수정 피해 {0}",
                        "Style": "<b><i>강조</i></b>",
                    }.items()
                },
            )
            contents = b"".join(archive.read(name) for name in archive.namelist())
            for restricted in (
                self.assets.read_bytes(),
                self.assembly.read_bytes(),
                b"Fixture damage",
                b" fixture notes",
                "기존 피해".encode(),
                official.encode(),
                str(self.edits).encode(),
            ):
                self.assertNotIn(restricted, contents)

    def test_empty_and_unchanged_edits_leave_previous_archive(self) -> None:
        self.archive.write_bytes(b"previous archive")
        self.write_edits()
        self.assertIsNone(self.build())
        self.installation.assert_not_called()
        self.write_edits(Damage="기존 피해 {0}")
        self.assertEqual(self.run_cli(), (0, "No changed edits. No archive written.\n", ""))
        self.assertEqual(self.archive.read_bytes(), b"previous archive")
        self.assertEqual(list(self.output.iterdir()), [self.archive])

    def test_unchanged_official_text_does_not_need_a_token_repair(self) -> None:
        # The fingerprint covers the English source and notes, not the official translation.
        term = self.terms[0]
        original = "기존 문구"
        localized = replace(
            term, translations=(term.translations[0], original, term.translations[2])
        )
        table = replace(self.data.table, terms=(localized, *self.terms[1:]))
        self.installation.return_value = replace(self.data, table=table)
        self.write_edits(Damage=original)
        self.assertIsNone(self.build())
        self.write_edits(Damage=original, Kept="변경한 문구")
        self.assertEqual(self.build(), self.archive)
        with zipfile.ZipFile(self.archive) as archive:
            overlay = json.loads(archive.read(PACKAGE_PLUGIN + "overlay.json"))
            self.assertEqual(list(overlay["terms"]), ["Kept"])
        self.write_edits(Damage="변경한 문구")
        with self.assertRaisesRegex(ValueError, "protected tokens"):
            self.build()

    def test_rejects_malformed_json_and_duplicate_term_or_field(self) -> None:
        for payload in (
            b"[" * 3_000 + b"]" * 3_000,
            b"not-json",
            b"{}" + b" " * (1024 * 1024),
            b"[]",
            b'{"Damage": {}, "Damage": {}}',
            b'{"Damage": {"translation": "x", "translation": "y"}}',
            b'{"Damage": {"translation": 1, "sourceFingerprint": "x"}}',
            b'{"Damage": {"translation": " ", "sourceFingerprint": "x"}}',
            b'{"Damage": {"translation": "x", "sourceFingerprint": "x", "status": "approved"}}',
        ):
            with self.subTest(length=len(payload), prefix=payload[:16]):
                self.edits.write_bytes(payload)
                self.assertEqual(self.run_cli()[0], 2)
                self.assertEqual(list(self.output.iterdir()), [])
        self.installation.assert_not_called()

    def test_binds_steam_build_both_game_hashes_and_parsed_identity(self) -> None:
        for path in (self.appmanifest, self.assets, self.assembly):
            with self.subTest(file=path.name):
                original = path.read_bytes()
                path.write_bytes(b"substituted fixture input")
                with self.assertRaisesRegex(ValueError, "Steam build or game files"):
                    self.build()
                path.write_bytes(original)
        self.installation.assert_not_called()
        for field, value in (
            ("build_id", "wrong"),
            ("unity_version", "wrong"),
            ("asset_sha256", "0" * 64),
            ("table", replace(self.data.table, terms=self.terms[:-1])),
        ):
            with self.subTest(field=field):
                self.installation.return_value = replace(self.data, **{field: value})
                with self.assertRaisesRegex(ValueError, "I2 source identity"):
                    self.build()
        self.assertEqual(list(self.output.iterdir()), [])

    def test_requires_unique_installed_terms_and_locks_source_fingerprints(self) -> None:
        duplicated_table = replace(self.data.table, terms=(*self.terms[:-1], self.terms[0]))
        self.installation.return_value = replace(self.data, table=duplicated_table)
        with self.assertRaisesRegex(ValueError, "duplicate term"):
            self.build()
        changed_term = replace(self.terms[0], description="changed fixture context")
        changed_table = replace(self.data.table, terms=(changed_term, *self.terms[1:]))
        self.installation.return_value = replace(self.data, table=changed_table)
        with self.assertRaisesRegex(ValueError, "source fingerprint"):
            self.build()
        self.installation.return_value = self.data
        for unknown in ("Unlocked", "Absent"):
            self.write_edits(**{unknown: "수정"})
            with self.subTest(term=unknown), self.assertRaisesRegex(ValueError, "supported locked"):
                self.build()
        self.write_edits(Damage="{0} 수정")
        valid_edits = self.edits.read_text(encoding="utf-8")
        stale = valid_edits.replace(self.fingerprint(self.terms[0]), "0" * 64)
        self.edits.write_text(stale, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "source fingerprint"):
            self.build()
        self.edits.write_text(valid_edits, encoding="utf-8")
        self.lock["terms"]["Damage"]["sourceFingerprint"] = "0" * 64
        self.save_lock()
        with self.assertRaisesRegex(ValueError, "source fingerprint"):
            self.build()
        self.assertEqual(list(self.output.iterdir()), [])

    def test_enforces_braces_protected_tokens_and_markup(self) -> None:
        for invalid in ("수정", "{{0}}", "{0}}", "{{0}", "}{0}{"):
            self.write_edits(Damage=invalid)
            with self.subTest(edit=invalid), self.assertRaisesRegex(ValueError, "protected tokens"):
                self.build()
        self.write_edits(Style="<b><i>강조</b></i>")
        with self.assertRaisesRegex(ValueError, "unbalanced markup"):
            self.build()
        self.assertEqual(list(self.output.iterdir()), [])

    def test_uses_the_fingerprint_bound_locked_token_repair(self) -> None:
        malformed, repaired = '<sprite name="FIXTURE>', '<sprite name="FIXTURE">'
        style = replace(self.terms[1], translations=(malformed, "", ""))
        self.terms = (self.terms[0], style, *self.terms[2:])
        table = replace(self.data.table, terms=self.terms)
        self.installation.return_value = replace(self.data, table=table)
        fingerprint = self.fingerprint(style)
        self.lock["terms"]["Style"]["sourceFingerprint"] = fingerprint
        self.lock["terms"]["Style"]["protectedTokens"] = [malformed]
        self.save_lock()
        with patch.dict(
            "peglin_l10n.validation._LOCKED_SPRITE_TAG_REPAIRS",
            {
                "Style": {
                    "steamBuildId": self.data.build_id,
                    "sourceFingerprint": fingerprint,
                    "sourceToken": malformed,
                    "translationToken": repaired,
                }
            },
        ):
            self.write_edits(Style=f"시험 {malformed}")
            with self.assertRaisesRegex(ValueError, "protected tokens"):
                self.build()
            self.write_edits(Style=f"시험 {repaired}")
            self.assertEqual(self.build(), self.archive)

    def test_rechecks_installed_files_before_packaging(self) -> None:
        self.archive.write_bytes(b"previous archive")

        def installation(*args: object) -> InstallationData:
            self.assembly.write_bytes(b"replaced after initial check")
            return self.data

        self.installation.side_effect = installation
        with self.assertRaisesRegex(ValueError, "Steam build or game files"):
            self.build()
        self.assertEqual(self.archive.read_bytes(), b"previous archive")

    def test_rejects_runtime_replacement_after_provenance_check(self) -> None:
        def substitute_runtime(*args: object) -> Path:
            path = validate_runtime_provenance(*args)
            path.write_bytes(b"changed after the provenance check")
            return path

        with (
            patch("peglin_l10n.local_candidate.validate_runtime_provenance", substitute_runtime),
            self.assertRaisesRegex(ValueError, "plugin bytes changed"),
        ):
            self.build()
        self.assertEqual(list(self.output.iterdir()), [])

    def test_rejects_unsafe_destinations_and_input_aliases(self) -> None:
        game_alias = self.output / "game-alias"
        game_alias.symlink_to(self.game, target_is_directory=True)
        for directory in (self.project, self.game, game_alias):
            with self.subTest(directory=directory), self.assertRaisesRegex(ValueError, "outside"):
                self.build(directory)
        self.output.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "owner-private"):
            self.build()
        self.output.chmod(0o700)

        original = self.edits.read_bytes()
        self.archive.write_bytes(original)
        with self.assertRaisesRegex(ValueError, "replace the edit input"):
            self.build(edits=self.archive)
        self.assertEqual(self.archive.read_bytes(), original)
        self.archive.unlink()
        self.archive.hardlink_to(self.edits)
        with self.assertRaisesRegex(ValueError, "link to the edit input"):
            self.build()
        self.archive.unlink()
        self.archive.symlink_to(self.edits)
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.build()
        self.assertEqual(self.edits.read_bytes(), original)

    def test_failed_archive_write_keeps_previous_bytes_and_redacts_errors(self) -> None:
        self.assertEqual(self.build(), self.archive)
        previous = self.archive.read_bytes()
        self.write_edits(Damage="{0} 변경")
        with patch(
            "peglin_l10n.candidate.zipfile.ZipFile.writestr",
            side_effect=OSError(f"{self.edits}: {PRIVATE_INPUT}"),
        ):
            code, stdout, stderr = self.run_cli()
        self.assertEqual((code, stdout), (2, ""))
        self.assertIn("stopped safely", stderr)
        self.assertNotIn(PRIVATE_INPUT, stderr)
        self.assertNotIn(str(self.edits), stderr)
        self.assertEqual(self.archive.read_bytes(), previous)
        self.assertEqual(list(self.output.iterdir()), [self.archive])

    def test_interrupt_preserves_previous_archive_and_removes_staging(self) -> None:
        self.archive.write_bytes(b"previous archive")
        with patch("peglin_l10n.candidate.zipfile.ZipFile.writestr", side_effect=KeyboardInterrupt):
            code, stdout, stderr = self.run_cli()
        self.assertEqual((code, stdout), (130, ""))
        self.assertIn("interrupted", stderr)
        self.assertEqual(self.archive.read_bytes(), b"previous archive")
        self.assertEqual(list(self.output.iterdir()), [self.archive])

    def test_cli_redacts_unexpected_arguments(self) -> None:
        for extra in ((str(self.edits), PRIVATE_INPUT), (f"--help={self.edits}",)):
            with self.subTest(extra=extra):
                code, stdout, stderr = self.run_cli(*extra)
                self.assertEqual((code, stdout), (2, ""))
                self.assertNotIn(PRIVATE_INPUT, stderr)
                self.assertNotIn(str(self.edits), stderr)
                self.assertIn("build-local-candidate", stderr)
        self.installation.assert_not_called()
