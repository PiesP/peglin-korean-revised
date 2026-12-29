from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from peglin_l10n import atomic_write, patching
from peglin_l10n.cli import main
from peglin_l10n.extract import CSV_FIELDS
from peglin_l10n.fingerprints import source_fingerprint
from peglin_l10n.patching import create_locked_overlay_patch
from peglin_l10n.release import build_release_candidate
from peglin_l10n.source_lock import (
    DEFAULT_PLUGIN_SOURCE_INPUTS,
    plugin_source_inputs_sha256,
    read_source_lock,
    sha256_file,
    validate_runtime_provenance,
)
from peglin_l10n.validation import (
    TRANSLATION_FIELDS,
    lint_overrides,
    protected_tokens,
    read_translation_directory,
    validate,
    validate_locked_translations,
)


class TranslationDirectoryTests(unittest.TestCase):
    def test_brace_escapes_are_distinct_from_placeholders_and_game_tokens(self) -> None:
        self.assertEqual(
            ["{{", "}}", "{0}", "{0}", "{vertexp}", "{[COUNT]}", "{/vertexp}"],
            protected_tokens("{{0}} {0}{0} {vertexp}{[COUNT]}{/vertexp}"),
        )

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.terms = self.root / "translation" / "terms"
        self.terms.mkdir(parents=True)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _write_csv(
        self,
        name: str,
        rows: list[dict[str, str]],
        fields: tuple[str, ...] = TRANSLATION_FIELDS,
    ) -> None:
        with (self.terms / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def test_rejects_malformed_header(self) -> None:
        self._write_csv(
            "general.csv",
            [{"Term": "Bomb", "Translation": "폭탄"}],
            ("Term", "Translation"),
        )
        with self.assertRaisesRegex(ValueError, "exact columns"):
            read_translation_directory(self.terms)

    def test_rejects_incomplete_or_malformed_csv_records(self) -> None:
        for record, diagnostic in (
            ("Test,번역,draft,\n", "must contain 5 columns, found 4"),
            ("Test,번역,draft,,,\n", "must contain 5 columns, found 6"),
            ('Test,번역,draft,,"unfinished\n', "invalid CSV"),
            ('Test,번역 "인용",draft,,\n', "quote in an unquoted field"),
        ):
            with self.subTest(record=record):
                (self.terms / "general.csv").write_text(
                    ",".join(TRANSLATION_FIELDS) + "\n" + record, encoding="utf-8"
                )
                with self.assertRaisesRegex(ValueError, rf"general\.csv line 2.*{diagnostic}"):
                    read_translation_directory(self.terms)

    def test_preserves_quoted_multiline_values_and_explicit_empty_fields(self) -> None:
        (self.terms / "general.csv").write_text(
            ",".join(TRANSLATION_FIELDS) + '\nTest,"번역, ""인용""\n다음 줄",draft,,\n',
            encoding="utf-8",
        )
        row = read_translation_directory(self.terms)["Test"]
        self.assertEqual(row["Translation"], '번역, "인용"\n다음 줄')
        self.assertEqual(row["ReviewedBuildId"], "")
        self.assertEqual(row["Comment"], "")

    def test_rejects_duplicate_keys_across_files(self) -> None:
        row = {
            "Term": "Bomb",
            "Translation": "폭탄",
            "Status": "draft",
            "ReviewedBuildId": "",
            "Comment": "",
        }
        self._write_csv("general.csv", [row])
        self._write_csv("menu.csv", [row])
        with self.assertRaisesRegex(ValueError, "Duplicate term key"):
            read_translation_directory(self.terms)

    def test_reports_missing_key_invalid_fingerprint_and_token_mismatch(self) -> None:
        self._write_csv(
            "general.csv",
            [
                {
                    "Term": "Damage",
                    "Translation": "피해",
                    "Status": "draft",
                    "ReviewedBuildId": "",
                    "Comment": "",
                }
            ],
        )
        lock = {
            "schemaVersion": 1,
            "kind": "peglin-korean-source-lock",
            "game": "Peglin",
            "steamAppId": "1296610",
            "language": "ko",
            "steamBuildId": "1",
            "unityVersion": "2022.3",
            "resourcesAssetsSha256": "a" * 64,
            "assemblyCSharpSha256": "b" * 64,
            "sourceRowCount": 2,
            "translationCount": 2,
            "runtime": {
                "path": "runtime/PeglinKoreanRevised.dll",
                "pluginVersion": "0.1.2",
                "sha256": "c" * 64,
                "sourceInputsSha256": "d" * 64,
            },
            "terms": {
                "Damage": {
                    "category": "General",
                    "file": "general.csv",
                    "sourceFingerprint": "not-a-hash",
                    "protectedTokens": ["{0}"],
                },
                "Missing": {
                    "category": "General",
                    "file": "general.csv",
                    "sourceFingerprint": "f" * 64,
                    "protectedTokens": [],
                },
            },
        }
        summary, issues = validate_locked_translations(self.terms, lock)
        self.assertEqual(3, summary["errors"])
        self.assertEqual(
            {
                "INVALID_LOCKED_FINGERPRINT",
                "MISSING_TRANSLATION_TERM",
                "PROTECTED_TOKEN_MISMATCH",
            },
            {issue.code for issue in issues},
        )

    def test_visible_text_exceptions_are_scoped_to_reviewed_terms(self) -> None:
        for term, valid, invalid in (
            ("Assets/Silver SDF-lfs", "Silver SDF-ko-lfs", "임의 글꼴"),
            ("Menu/three_question_marks", "???", "..."),
            ("Menu/Test", "시작", "???"),
            ("Menu/Test", "시작", "Silver SDF-ko-lfs"),
            ("Menu/Test", "시작", "Steam 시작"),
            ("Menu/steam_follow_message", "Steam에서 RNG 팔로우", "Steam에서 Follow"),
            ("Menu/steam_follow_message", "Steam에서 팔로우", "SteamSteam 팔로우"),
            ("peglin_mechanic_description", "『Slay the Spire』처럼", "the 게임"),
            ("Orbs/dagger_name", "단구", "단구 x Y X X"),
            ("Statuses/echo_desc", "메아리 X로 X% 추가", "메아리 X로 추가"),
            ("Statuses/echo_desc", "메아리 X로 X% 추가", "메아리 XX로 추가"),
            ("Statuses/echo_desc", "메아리 X로 X% 추가", "메아리 X로 X% 추가 X"),
            ("Orbs/crit_buffs_regular_damage", "X와 X, Y와 Y", "X와 Y, X와 X"),
            ("Statuses/test", "<style=hit>명중</style>", "<style=hit>명중 XP</style>"),
        ):
            with self.subTest(term=term, invalid=invalid):
                lock = {
                    "terms": {
                        term: {
                            "file": "general.csv",
                            "sourceFingerprint": "a" * 64,
                            "protectedTokens": protected_tokens(valid),
                        }
                    }
                }
                for text, expected in ((valid, []), (invalid, ["UNREVIEWED_TRANSLATION_TEXT"])):
                    self._write_csv(
                        "general.csv", [{"Term": term, "Translation": text, "Status": "draft"}]
                    )
                    _, issues = validate_locked_translations(self.terms, lock)
                    self.assertEqual(expected, [issue.code for issue in issues])

    def test_review_warnings_are_specific_and_do_not_fail_lint(self) -> None:
        cases = [
            (
                "Orbs/healing_slime",
                "orbs.csv",
                "<style=hit>활성화</style>",
            ),
            (
                "Orbs/test_activate_style",
                "orbs.csv",
                "<style=activate>활성화</style>",
            ),
            (
                "Orbs/test_activation_outside_hit",
                "orbs.csv",
                "활성화",
            ),
            (
                "Dialogue System/Conversation/Test/FixedParticle",
                "dialogue-system.csv",
                "[var=orb0]를 포기합니다. [var=orb1]라는 구슬도 봅니다.",
            ),
            (
                "Dialogue System/Conversation/Test/InvariantParticle",
                "dialogue-system.csv",
                "구슬 이름은 [var=orb0]입니다.",
            ),
            (
                "Achievements/NEW_ACHIEVEMENT_16_48_DESC",
                "achievements.csv",
                "페인보우(슬라임)를 처치하세요.",
            ),
            (
                "Challenges/taste_the_painbow_desc",
                "challenges.csv",
                "페인보우 슬라임드롭이 쫓아옵니다.",
            ),
            (
                "Enemies/slime_painbow_lore",
                "enemies.csv",
                "무지개 슬라임드롭의 최종 형태입니다.",
            ),
            (
                "Enemies/slime_painbow_name",
                "enemies.csv",
                "페인보우 슬라임드롭",
            ),
            (
                "Enemies/slime_rainbow_name",
                "enemies.csv",
                "무지개 슬라임드롭",
            ),
            (
                "Enemies/other_enemy_name",
                "enemies.csv",
                "별도의 적 이름",
            ),
            (
                "Relics/mental_mantle_desc",
                "relics.csv",
                '페그 <sprite name="PEG>',
            ),
            (
                "Relics/lifesteal_peg_hit_desc",
                "relics.csv",
                "페그 <sprite name=PEG>",
            ),
            (
                "Relics/valid_sprite_tag",
                "relics.csv",
                '페그 <sprite name="PEG">',
            ),
        ]
        rows_by_file: dict[str, list[dict[str, str]]] = {}
        lock_terms = {}
        for term, filename, translation in cases:
            rows_by_file.setdefault(filename, []).append(
                {
                    "Term": term,
                    "Translation": translation,
                    "Status": "draft",
                    "ReviewedBuildId": "",
                    "Comment": "",
                }
            )
            lock_terms[term] = {
                "category": term.split("/", 1)[0],
                "file": filename,
                "sourceFingerprint": "a" * 64,
                "protectedTokens": protected_tokens(translation),
            }
        for filename, rows in rows_by_file.items():
            self._write_csv(filename, rows)

        lock = {
            "schemaVersion": 1,
            "kind": "peglin-korean-source-lock",
            "game": "Peglin",
            "steamAppId": "1296610",
            "language": "ko",
            "steamBuildId": "1",
            "unityVersion": "2022.3",
            "resourcesAssetsSha256": "a" * 64,
            "assemblyCSharpSha256": "b" * 64,
            "sourceRowCount": len(lock_terms),
            "translationCount": len(lock_terms),
            "runtime": {
                "path": "runtime/PeglinKoreanRevised.dll",
                "pluginVersion": "0.1.2",
                "sha256": "c" * 64,
                "sourceInputsSha256": "d" * 64,
            },
            "terms": lock_terms,
        }
        (self.terms.parent / "source-lock.json").write_text(json.dumps(lock), encoding="utf-8")

        summary, issues = validate_locked_translations(self.terms, lock)
        warnings = [issue for issue in issues if issue.severity == "warning"]
        self.assertEqual(0, summary["errors"])
        self.assertEqual(4, summary["warnings"])
        self.assertEqual(4, len(warnings))
        self.assertEqual(
            {
                "CANONICAL_NAME_DRIFT",
                "FIXED_ORB_NAME_PARTICLE",
                "HIT_STYLE_TERM_COLLISION",
                "MALFORMED_LOCKED_SPRITE_TAG",
            },
            {issue.code for issue in warnings},
        )
        self.assertEqual(
            {
                "Orbs/healing_slime",
                "Dialogue System/Conversation/Test/FixedParticle",
                "Achievements/NEW_ACHIEVEMENT_16_48_DESC",
                "Relics/mental_mantle_desc",
            },
            {issue.term for issue in warnings},
        )

        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["lint-overrides", "--translations", str(self.terms)])
        self.assertEqual(0, exit_code)

    def test_source_bound_sprite_tag_repairs_are_narrowly_allowed(self) -> None:
        cases = [
            (
                "Relics/lifesteal_peg_hit_desc",
                "5035aeae4c2eb68887b2bdc7c243933b342b9a979c540dee2b2551ac440cc894",
                "<style=heal2>Steal</style> <style=damage>1 health</style> "
                "from the targeted enemy for every {[INFERNAL_PEGS]} "
                '<sprite name="PEG> <style=activate>Activated</style>.',
                '<sprite name="PEG">를 {[INFERNAL_PEGS]}개 <style=activate>활성화</style>할 때마다 '
                "대상에게서 <style=damage>체력 1</style>을 <style=heal2>흡수</style>합니다.",
            ),
            (
                "Relics/mental_mantle_desc",
                "b20efa66db9d16dc666ea54a606f383891a4cce05ec0897e0a93caa40c5c2a57",
                "Immediately deal <style=damage>1 damage</style> to the targeted "
                'enemy for every {[DAMAGE_ON_PEG_COUNT]} <sprite name="PEG> '
                "<style=activate>Activated</style>.",
                '<sprite name="PEG">를 {[DAMAGE_ON_PEG_COUNT]}개 <style=activate>활성화</style>할 때마다 '
                "대상에게 즉시 <style=damage>대미지 1</style>을 줍니다.",
            ),
        ]
        rows = []
        lock_terms = {}
        for term, fingerprint, source, translation in cases:
            rows.append(
                {
                    "Term": term,
                    "Translation": translation,
                    "Status": "draft",
                    "ReviewedBuildId": "",
                    "Comment": "",
                }
            )
            lock_terms[term] = {
                "category": "Relics",
                "file": "relics.csv",
                "sourceFingerprint": fingerprint,
                "protectedTokens": protected_tokens(source),
            }
        self._write_csv("relics.csv", rows)
        lock = {"steamBuildId": "22988052", "terms": lock_terms}

        summary, issues = validate_locked_translations(self.terms, lock)
        self.assertEqual(0, summary["errors"])
        self.assertEqual(
            {"Relics/lifesteal_peg_hit_desc", "Relics/mental_mantle_desc"},
            {issue.term for issue in issues if issue.code == "MALFORMED_LOCKED_SPRITE_TAG"},
        )
        self.assertNotIn("PROTECTED_TOKEN_MISMATCH", {issue.code for issue in issues})

        invalid_locks = [
            (copy.deepcopy(lock), {cases[0][0]}),
            (
                copy.deepcopy(lock),
                {cases[0][0], cases[1][0]},
            ),
        ]
        invalid_locks[0][0]["terms"][cases[0][0]]["sourceFingerprint"] = "f" * 64
        invalid_locks[1][0]["steamBuildId"] = "22988053"
        for invalid_lock, expected_terms in invalid_locks:
            with self.subTest(
                build_id=invalid_lock["steamBuildId"],
                first_fingerprint=invalid_lock["terms"][cases[0][0]]["sourceFingerprint"],
            ):
                summary, issues = validate_locked_translations(self.terms, invalid_lock)
                self.assertEqual(len(expected_terms), summary["errors"])
                self.assertEqual(
                    expected_terms,
                    {issue.term for issue in issues if issue.code == "PROTECTED_TOKEN_MISMATCH"},
                )

        mutated_rows = copy.deepcopy(rows)
        mutated_rows[0]["Translation"] = mutated_rows[0]["Translation"].replace(
            '<sprite name="PEG">', '<sprite name="OTHER">'
        )
        self._write_csv("relics.csv", mutated_rows)
        summary, issues = validate_locked_translations(self.terms, lock)
        self.assertEqual(1, summary["errors"])
        self.assertEqual(
            {cases[0][0]},
            {issue.term for issue in issues if issue.code == "PROTECTED_TOKEN_MISMATCH"},
        )

    def test_snapshot_uses_source_bound_sprite_tag_repairs(self) -> None:
        cases = [
            (
                "Relics/lifesteal_peg_hit_desc",
                "<style=heal2>Steal</style> <style=damage>1 health</style> "
                "from the targeted enemy for every {[INFERNAL_PEGS]} "
                '<sprite name="PEG> <style=activate>Activated</style>.',
                "Changed to Activated in v1.2.0 to match its actual functionality",
                "5035aeae4c2eb68887b2bdc7c243933b342b9a979c540dee2b2551ac440cc894",
            ),
            (
                "Relics/mental_mantle_desc",
                "Immediately deal <style=damage>1 damage</style> to the targeted "
                'enemy for every {[DAMAGE_ON_PEG_COUNT]} <sprite name="PEG> '
                "<style=activate>Activated</style>.",
                "",
                "b20efa66db9d16dc666ea54a606f383891a4cce05ec0897e0a93caa40c5c2a57",
            ),
        ]
        source_rows = []
        overrides = {}
        for term, english, dev_notes, fingerprint in cases:
            translation = english.replace('<sprite name="PEG>', '<sprite name="PEG">')
            row = {
                "Term": term,
                "Category": "Relics",
                "English": english,
                "DevNotes": dev_notes,
                "I2Description": "",
                "OfficialKorean": "",
                "RevisedKorean": english,
                "Status": "unreviewed",
                "Comment": "",
            }
            self.assertEqual(fingerprint, source_fingerprint(row))
            source_rows.append(row)
            overrides[term] = {
                "translation": translation,
                "status": "draft",
                "sourceFingerprint": fingerprint,
            }

        terms_path = self.root / "source.csv"
        manifest_path = self.root / "source.json"
        overrides_path = self.root / "overrides.json"

        def check(
            rows: list[dict[str, str]],
            entries: dict[str, dict[str, str]],
            build_id: str = "22988052",
        ) -> set[str]:
            with terms_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            manifest_path.write_text(json.dumps({"steamBuildId": build_id}), encoding="utf-8")
            overrides_path.write_text(
                json.dumps({"terms": entries, "schemaVersion": 1}), encoding="utf-8"
            )
            _, issues = validate(
                terms_path, overrides_path=overrides_path, source_manifest_path=manifest_path
            )
            return {issue.term for issue in issues if issue.code == "PROTECTED_TOKEN_MISMATCH"}

        self.assertEqual(set(), check(source_rows, overrides))
        repaired_rows = copy.deepcopy(source_rows)
        for row in repaired_rows:
            row["RevisedKorean"] = overrides[row["Term"]]["translation"]
        self.assertEqual(set(), check(repaired_rows, overrides))
        self.assertEqual({case[0] for case in cases}, check(source_rows, overrides, "22988053"))

        changed_rows = copy.deepcopy(source_rows)
        changed_rows[0]["DevNotes"] += "."
        self.assertEqual({cases[0][0]}, check(changed_rows, overrides))

        changed_overrides = copy.deepcopy(overrides)
        changed_overrides[cases[0][0]]["translation"] = changed_overrides[cases[0][0]][
            "translation"
        ].replace('<sprite name="PEG">', '<sprite name="OTHER">')
        self.assertEqual({cases[0][0]}, check(source_rows, changed_overrides))

    def test_glossary_does_not_split_hyphenated_game_names(self) -> None:
        terms_path = self.root / "source.csv"
        source_rows = [
            {
                "Term": "Orbs/bomborb_name",
                "Category": "Orbs",
                "English": "Bob-Orb",
                "DevNotes": "",
                "I2Description": "",
                "OfficialKorean": "터지구",
                "RevisedKorean": "터지구",
                "Status": "unreviewed",
                "Comment": "",
            },
            {
                "Term": "Orbs/portal_name",
                "Category": "Orbs",
                "English": "Jack-Orb-Lantern",
                "DevNotes": "",
                "I2Description": "",
                "OfficialKorean": "할로윈을 즐기라구",
                "RevisedKorean": "할로윈을 즐기라구",
                "Status": "unreviewed",
                "Comment": "",
            },
            {
                "Term": "Orbs/orb_bonus_desc",
                "Category": "Orbs",
                "English": "Gain an Orb",
                "DevNotes": "",
                "I2Description": "",
                "OfficialKorean": "구슬을 얻습니다.",
                "RevisedKorean": "획득합니다.",
                "Status": "unreviewed",
                "Comment": "",
            },
        ]
        with terms_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(source_rows)

        glossary_path = self.root / "glossary.csv"
        with glossary_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=("Term", "PreferredKorean"),
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerow({"Term": "orb", "PreferredKorean": "구슬"})

        overrides_path = self.root / "overrides.json"
        overrides_path.write_text(
            json.dumps(
                {
                    "Orbs/bomborb_name": {
                        "translation": "터지구",
                        "status": "draft",
                        "sourceFingerprint": source_fingerprint(source_rows[0]),
                    }
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        _, issues = validate(terms_path, glossary_path, overrides_path)
        glossary_mismatches = [issue.term for issue in issues if issue.code == "GLOSSARY_MISMATCH"]
        self.assertEqual(["Orbs/orb_bonus_desc"], glossary_mismatches)


class TrackedReleaseProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        project = Path(__file__).resolve().parents[1]
        self.lock = read_source_lock(project / "translation" / "source-lock.json")
        for relative in (
            "runtime/PeglinKoreanRevised.dll",
            "translation/runtime-retention.json",
            *DEFAULT_PLUGIN_SOURCE_INPUTS,
        ):
            destination = self.root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(project / relative, destination)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_current_runtime_is_bound_to_all_compiled_inputs(self) -> None:
        plugin = validate_runtime_provenance(self.root, self.lock)
        self.assertEqual(self.root / self.lock["runtime"]["path"], plugin)
        self.assertEqual(
            plugin_source_inputs_sha256(self.root),
            self.lock["runtime"]["sourceInputsSha256"],
        )

    def test_historical_receipt_remains_frozen_and_separate(self) -> None:
        receipt = self.root / "translation/runtime-retention.json"
        self.assertEqual(
            "15bfc481972495861ec29ca0f891fe491000c9e45495624576185dd6684807b7",
            sha256_file(receipt),
        )
        self.assertEqual(
            "ca98144293456f77e9b35f0b7e72ee88f6dab2a91a3d85623ce9b4d5aa1bd2a6",
            json.loads(receipt.read_text())["runtimeSha256"],
        )
        self.assertNotEqual(
            json.loads(receipt.read_text())["runtimeSha256"], self.lock["runtime"]["sha256"]
        )

    def test_compiled_source_modification_addition_and_deletion_fail_closed(self) -> None:
        for mutation in ("modified", "added", "deleted"):
            with self.subTest(mutation=mutation):
                with tempfile.TemporaryDirectory() as temporary:
                    other = Path(temporary)
                    shutil.copytree(self.root, other, dirs_exist_ok=True)
                    file = other / "plugin/OverlaySession.cs"
                    if mutation == "modified":
                        file.write_bytes(file.read_bytes() + b"// changed\n")
                    elif mutation == "added":
                        (other / "plugin/NewSource.cs").write_text("class NewSource {}\n")
                    else:
                        file.unlink()
                    with self.assertRaisesRegex(ValueError, "source inputs|compiled sources"):
                        validate_runtime_provenance(other, self.lock)

    def test_dll_change_and_stale_source_lock_are_rejected(self) -> None:
        plugin = self.root / "runtime/PeglinKoreanRevised.dll"
        plugin.write_bytes(plugin.read_bytes() + b"changed")
        with self.assertRaisesRegex(ValueError, "Tracked runtime plugin hash"):
            validate_runtime_provenance(self.root, self.lock)
        plugin.write_bytes(plugin.read_bytes()[:-7])
        self.lock["runtime"]["sourceInputsSha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source inputs do not match"):
            validate_runtime_provenance(self.root, self.lock)


class ReleasePackagingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "translation" / "terms").mkdir(parents=True)
        (self.root / "runtime").mkdir()
        (self.root / "plugin").mkdir()
        (self.root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
        (self.root / "TRANSLATION-NOTICE.txt").write_text(
            "Translation data notice\n", encoding="utf-8"
        )
        self.plugin_inputs = (
            "plugin/NuGet.Config",
            "plugin/PeglinKoreanRevised.csproj",
            "plugin/Plugin.cs",
            "plugin/packages.lock.json",
        )
        plugin_sources = {
            "plugin/NuGet.Config": "<configuration />\n",
            "plugin/PeglinKoreanRevised.csproj": (
                "<Project><PropertyGroup><Version>0.1.2</Version></PropertyGroup></Project>\n"
            ),
            "plugin/Plugin.cs": (
                'namespace Test { [BepInPlugin("id", "name", "0.1.2")] public class Plugin {} }\n'
            ),
            "plugin/packages.lock.json": "{}\n",
        }
        for path, contents in plugin_sources.items():
            (self.root / path).write_text(contents, encoding="utf-8")
        plugin = self.root / "runtime" / "PeglinKoreanRevised.dll"
        plugin.write_bytes(b"test-plugin")
        terms = self.root / "translation" / "terms" / "general.csv"
        with terms.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=TRANSLATION_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerow(
                {
                    "Term": "Damage",
                    "Translation": "피해 {0}",
                    "Status": "draft",
                    "ReviewedBuildId": "",
                    "Comment": "",
                }
            )
        self.lock = {
            "schemaVersion": 1,
            "kind": "peglin-korean-source-lock",
            "game": "Peglin",
            "steamAppId": "1296610",
            "language": "ko",
            "steamBuildId": "123",
            "unityVersion": "2022.3.62f2",
            "resourcesAssetsSha256": "a" * 64,
            "assemblyCSharpSha256": "b" * 64,
            "sourceRowCount": 1,
            "translationCount": 1,
            "runtime": {
                "path": "runtime/PeglinKoreanRevised.dll",
                "pluginVersion": "0.1.2",
                "sha256": hashlib.sha256(plugin.read_bytes()).hexdigest(),
                "sourceInputsSha256": plugin_source_inputs_sha256(self.root, self.plugin_inputs),
            },
            "terms": {
                "Damage": {
                    "category": "General",
                    "file": "general.csv",
                    "sourceFingerprint": "e" * 64,
                    "protectedTokens": ["{0}"],
                }
            },
        }
        self.lock_path = self.root / "translation" / "source-lock.json"
        self._write_lock()

    def _write_lock(self) -> None:
        self.lock_path.write_text(
            json.dumps(self.lock, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_release_outputs_are_deterministic_and_revision_bound(self) -> None:
        first = self.root / "first"
        second = self.root / "second"
        build_release_candidate(
            self.root / "translation" / "terms",
            self.lock_path,
            self.root,
            "abc123",
            first,
            release_tag="peglin-ko-v1.0.0-rc.1",
            plugin_source_inputs=self.plugin_inputs,
        )
        build_release_candidate(
            self.root / "translation" / "terms",
            self.lock_path,
            self.root,
            "abc123",
            second,
            release_tag="peglin-ko-v1.0.0-rc.1",
            plugin_source_inputs=self.plugin_inputs,
        )
        first_files = {path.name: path.read_bytes() for path in first.iterdir()}
        second_files = {path.name: path.read_bytes() for path in second.iterdir()}
        self.assertEqual(first_files, second_files)
        if os.name != "nt":
            for path in first.iterdir():
                self.assertEqual(0o644, path.stat().st_mode & 0o777, path.name)
        overlay_name = next(
            name
            for name in first_files
            if name.endswith(".json") and name != "release-manifest.json"
        )
        overlay = json.loads(first_files[overlay_name])
        self.assertEqual(
            (json.dumps(overlay, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            first_files[overlay_name],
        )
        manifest = json.loads(first_files["release-manifest.json"])
        self.assertEqual(
            (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            first_files["release-manifest.json"],
        )
        self.assertEqual(2, manifest["schemaVersion"])
        self.assertEqual("abc123", manifest["sourceRevision"])
        self.assertEqual("peglin-ko-v1.0.0-rc.1", manifest["releaseTag"])
        self.assertTrue(manifest["prerelease"])
        self.assertEqual("draft", manifest["status"])
        self.assertIn(
            "peglin-ko-v1.0.0-rc.1",
            first_files["release-notes.md"].decode("utf-8"),
        )
        release_notes = first_files["release-notes.md"].decode("utf-8")
        self.assertIn("원본 번역 표의 1개 항목 중 번역 대상 1개를 모두 수록했습니다", release_notes)
        self.assertIn("게임 내 검수 승인 0개, 초안 1개", release_notes)
        self.assertIn("비공식 한국어 패치 v1.0.0-rc.1 시험판", release_notes)
        self.assertIn("번역 검수 상태는 `draft`", release_notes)
        self.assertIn("게임에서 아직 검수하지 않은 문구가 있습니다", release_notes)
        self.assertIn("빌드 **123**", release_notes)
        self.assertIn("issues/new?template=translation-suggestion.yml", release_notes)
        self.assertIn("issues/new?template=patch-problem.yml", release_notes)
        self.assertIn("releases/tag/peglin-ko-v1.0.0-rc.1", release_notes)
        self.assertIn("PeglinKoreanRevised-123-aaaaaaaa.zip", release_notes)
        self.assertIn(
            "blob/peglin-ko-v1.0.0-rc.1/README.md",
            release_notes,
        )
        self.assertEqual(
            hashlib.sha256(first_files["LICENSE"]).hexdigest(),
            manifest["artifacts"]["LICENSE"],
        )
        self.assertEqual(
            hashlib.sha256(first_files["TRANSLATION-NOTICE.txt"]).hexdigest(),
            manifest["artifacts"]["TRANSLATION-NOTICE.txt"],
        )
        candidate_name = next(name for name in first_files if name.endswith(".zip"))
        with zipfile.ZipFile(first / candidate_name) as archive:
            package_manifest = json.loads(
                archive.read("BepInEx/plugins/PeglinKoreanRevised/manifest.json")
            )
            package_readme = archive.read("README.md").decode("utf-8")
            self.assertEqual(first_files["LICENSE"], archive.read("LICENSE"))
            self.assertEqual(
                first_files["TRANSLATION-NOTICE.txt"],
                archive.read("TRANSLATION-NOTICE.txt"),
            )
        for guide in (package_readme, release_notes):
            for section in (
                "처음 설치할 때",
                "업데이트와 복구",
                "번역이 바뀌지 않을 때",
                "번역 범위와 오류 신고",
            ):
                self.assertIn(f"## {section}", guide)
            self.assertIn("r2modman", guide)
            self.assertIn("Preloader.Entrypoint", guide)
            self.assertIn("다른 설정은 그대로", guide)
            self.assertIn("같은 이름의 폴더", guide)
            self.assertIn("두 버전의 파일을 섞지 마세요", guide)
            self.assertIn("현재 게임 빌드를 지원할 때만", guide)
            self.assertIn("다른 모드가 BepInEx", guide)
            self.assertIn("공개됩니다", guide)
            self.assertIn("비공식 커뮤니티 패치", guide)
            self.assertNotIn(str(self.root), guide)
            self.assertNotIn("22988052", guide)
            self.assertNotIn("첫 정식판", guide)
            self.assertNotIn("16개", guide)
        self.assertIn("Peglin.exe", package_readme)
        self.assertIn("Type = MonoBehaviour", package_readme)
        self.assertIn("BepInEx/plugins/PeglinKoreanRevised", package_readme)

        self.assertIn("수동 설치 후 폴더 구조", package_readme)
        self.assertIn("├── Peglin.exe", package_readme)
        self.assertIn("├── README.md", package_readme)
        self.assertIn("└── TRANSLATION-NOTICE.txt", package_readme)
        self.assertIn("검수 승인 0개, 초안 1개", package_readme)
        self.assertIn("정식판에도 검수 전 문구가 포함될 수 있습니다", package_readme)
        self.assertIn("빌드 **123**", package_readme)
        self.assertIn("실제 플레이에서 발견한 사용자 제보", package_readme)
        self.assertIn("issues/new?template=translation-suggestion.yml", package_readme)
        self.assertIn("AI 도구의 도움", package_readme)
        self.assertIn("BepInEx/LogOutput.log", package_readme)
        self.assertIn("실행에 사용한 Peglin 프로필", package_readme)
        self.assertIn("README.md#적용-상태-확인과-문제-해결", package_readme)
        self.assertIn("`Loaded`는 파일을 읽었다는 뜻이며 적용 완료가 아닙니다", package_readme)
        self.assertNotIn("Assembly-CSharp.dll SHA-256", package_readme)
        self.assertEqual(
            manifest["runtime"]["pluginVersion"],
            package_manifest["runtime"]["pluginVersion"],
        )

    def test_only_selected_release_highlights_are_published(self) -> None:
        directory = self.root / "docs/release-changes"
        directory.mkdir(parents=True)
        tag = "peglin-ko-v1.0.0-rc.3"
        filename = f"{tag}.ko.md"
        shutil.copyfile(
            Path(__file__).resolve().parents[1] / "docs/release-changes" / filename,
            directory / filename,
        )
        for suffix in ("-rc.3", "-rc.4", ""):
            with self.subTest(suffix=suffix):
                selected = "peglin-ko-v1.0.0" + suffix
                paths = build_release_candidate(
                    self.root / "translation/terms",
                    self.lock_path,
                    self.root,
                    "a" * 40,
                    self.root / selected,
                    release_tag=selected,
                    plugin_source_inputs=self.plugin_inputs,
                )
                notes = paths["releaseNotes"].read_text()
                self.assertIn("게임을 종료", notes)
                self.assertIn("백업한 폴더를 원래 위치로", notes)
                self.assertIn("Windows용 Steam 빌드만 지원", notes)
                self.assertIn("게임에서 아직 검수하지 않은", notes)
                if selected == tag:
                    self.assertIn("이전 시험판(rc.2)", notes)
                    self.assertIn("번역 파일을 한 번만", notes)
                    self.assertIn("번역을 불러오거나 장면이 바뀌면서", notes)
                    self.assertIn("지원 빌드와 번역 문구는 그대로", notes)
                    self.assertNotIn("/commits/", notes)
                else:
                    self.assertNotIn("이전 시험판(rc.2)", notes)
                    self.assertIn(f"/commits/{selected}", notes)

    def test_previous_release_is_compared_before_optional_highlights(self) -> None:
        previous = self.root / "previous"
        terms = self.root / "translation/terms"

        def build(tag, name, prior=None):
            return build_release_candidate(
                terms,
                self.lock_path,
                self.root,
                "a" * 40,
                self.root / name,
                release_tag=tag,
                plugin_source_inputs=self.plugin_inputs,
                previous_release=prior,
            )

        original = build("peglin-ko-v1.0.0", "previous")
        path = terms / "general.csv"
        path.write_text(path.read_text().replace("피해 {0}", "대미지 {0}"))
        tag = "peglin-ko-v1.0.1"
        generated = build(tag, "generated", previous)
        notes = generated["releaseNotes"].read_text()
        self.assertIn("이전 정식판 v1.0.0", notes)
        self.assertIn("한국어 문구 **1개**를 수정했습니다.", notes)
        self.assertNotIn("/commits/", notes)
        changes = self.root / "docs/release-changes"
        changes.mkdir(parents=True)
        (changes / f"{tag}.ko.md").write_text("용어를 통일했습니다.", encoding="utf-8")
        annotated = build(tag, "annotated", previous)
        marked = annotated["releaseNotes"].read_text()
        self.assertLess(marked.index("이전 정식판 v1.0.0"), marked.index("용어를 통일했습니다."))
        self.assertEqual(generated["candidate"].read_bytes(), annotated["candidate"].read_bytes())
        self.assertEqual(generated["overlay"].read_bytes(), annotated["overlay"].read_bytes())
        original["overlay"].write_bytes(original["overlay"].read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "overlay disagree"):
            build(tag, "corrupt", previous)
        self.assertFalse((self.root / "corrupt").exists())

    def test_future_notes_use_the_selected_build_archive_and_tag(self) -> None:
        tag = "peglin-ko-v2.3.4-rc.12"
        sha = "d" * 40
        self.lock["steamBuildId"] = "87654"
        self.lock["resourcesAssetsSha256"] = "1234abcd" * 8
        self._write_lock()
        changes = self.root / "docs/release-changes"
        changes.mkdir(parents=True)
        (changes / f"{tag}.ko.md").write_text("- 설정 메뉴를 다듬었습니다.\n", encoding="utf-8")
        paths = build_release_candidate(
            self.root / "translation/terms",
            self.lock_path,
            self.root,
            sha,
            self.root / "future",
            release_tag=tag,
            plugin_source_inputs=self.plugin_inputs,
        )
        notes = paths["releaseNotes"].read_text(encoding="utf-8")
        archive = paths["candidate"].name
        self.assertEqual("PeglinKoreanRevised-87654-1234abcd.zip", archive)
        self.assertIn("v2.3.4-rc.12 시험판", notes)
        self.assertIn("## v2.3.4-rc.12에서 달라진 점", notes)
        self.assertIn("- 설정 메뉴를 다듬었습니다.", notes)
        self.assertIn(f"/releases/download/{tag}/{archive}", notes)
        self.assertIn(f"/releases/download/{tag}/SHA256SUMS.txt", notes)
        self.assertIn(f"(Get-FileHash -Algorithm SHA256 .\\{archive}).Hash", notes)
        self.assertIn("ZIP 파일 이름이 적힌 줄", notes)
        self.assertIn(f"/commit/{sha}", notes)
        self.assertIn(f"/blob/{tag}/TRANSLATION-NOTICE.txt", notes)
        self.assertNotIn("v1.0.0", notes)
        with zipfile.ZipFile(paths["candidate"]) as z:
            readme = z.read("README.md").decode()
            self.assertIn("빌드 **87654**", readme)
            self.assertNotIn("설정 메뉴를 다듬었습니다", readme)
            self.assertNotIn(tag, readme)
            self.assertNotIn("Private local draft", readme)

    @unittest.skipIf(os.name == "nt", "The release workflow runs on Linux.")
    def test_linked_highlights_stop_generation_before_output(self) -> None:
        tag = "peglin-ko-v2.0.0"
        changes = self.root / "docs/release-changes"
        changes.mkdir(parents=True)
        (changes / f"{tag}.ko.md").symlink_to(self.root / "LICENSE")
        out = self.root / "release"
        with self.assertRaisesRegex(ValueError, "must not use symlinks"):
            build_release_candidate(
                self.root / "translation/terms",
                self.lock_path,
                self.root,
                "abc123",
                out,
                release_tag=tag,
                plugin_source_inputs=self.plugin_inputs,
            )
        self.assertFalse(out.exists())

    def test_approved_catalog_can_ship_as_a_prerelease_without_draft_claims(self) -> None:
        csv_path = self.root / "translation/terms/general.csv"
        csv_path.write_text(csv_path.read_text().replace(",draft,,", ",approved,123,"))
        root = self.root / "approved-rc"
        paths = build_release_candidate(
            csv_path.parent,
            self.lock_path,
            self.root,
            "a" * 40,
            root,
            release_tag="peglin-ko-v1.0.0-rc.3",
            plugin_source_inputs=self.plugin_inputs,
        )
        manifest = json.loads(paths["releaseManifest"].read_bytes())
        self.assertIs(manifest["prerelease"], True)
        self.assertEqual("approved", manifest["status"])
        notes = (root / "release-notes.md").read_text()
        self.assertIn("비공식 한국어 패치 v1.0.0-rc.3 시험판", notes)
        self.assertIn("게임 내 검수 승인 1개, 초안 0개", notes)
        self.assertNotIn("정식판에도 검수 전 문구", notes)
        self.assertNotIn("게임에서 아직 검수하지 않은 문구", notes)

    def test_optional_footprint_reconciles_zip_and_rejects_source_drift(self) -> None:
        (self.root / "pyproject.toml").write_text("[project]\nname = 'fixture'\n", encoding="utf-8")
        (self.root / "uv.lock").write_text("version = 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "config", "user.name", "Fixture"], check=True)
        subprocess.run(
            ["git", "-C", str(self.root), "config", "user.email", "fixture@example.invalid"],
            check=True,
        )
        subprocess.run(["git", "-C", str(self.root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(self.root), "commit", "-qm", "fixture"], check=True)
        source_sha = subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        output_dir = self.root / "reported-release"
        report_path = self.root / "footprint.json"
        build_release_candidate(
            self.root / "translation" / "terms",
            self.lock_path,
            self.root,
            source_sha,
            output_dir,
            release_tag="peglin-ko-v1.0.0-rc.1",
            plugin_source_inputs=self.plugin_inputs,
            footprint_report=report_path,
        )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(source_sha, report["source_revision"])
        self.assertEqual("current locked plugin inputs", report["runtime_provenance"]["origin"])
        self.assertEqual(
            report["runtime_provenance"]["locked_source_inputs_sha256"],
            report["runtime_provenance"]["current_source_inputs_sha256"],
        )
        self.assertEqual(7, len(list(output_dir.iterdir())))
        self.assertEqual(6, len(report["install_zip"]["members"]))
        zip_path = next(output_dir.glob("*.zip"))
        self.assertEqual(
            hashlib.sha256(zip_path.read_bytes()).hexdigest(), report["install_zip"]["sha256"]
        )
        self.assertEqual(zip_path.stat().st_size, report["install_zip"]["bytes"])
        self.assertEqual(
            report["install_zip"]["bytes"],
            report["install_zip"]["member_compressed_bytes"]
            + report["install_zip"]["container_overhead_bytes"],
        )
        self.assertGreater(report["install_zip"]["container_overhead_bytes"], 0)
        with zipfile.ZipFile(zip_path) as archive:
            for row in report["install_zip"]["members"]:
                info = archive.getinfo(row["name"])
                self.assertEqual(info.file_size, row["uncompressed_bytes"])
                self.assertEqual(info.compress_size, row["compressed_bytes"])
                self.assertEqual(hashlib.sha256(archive.read(info)).hexdigest(), row["sha256"])
        self.assertEqual(
            report["standalone_overlay"]["sha256"],
            next(
                row["sha256"]
                for row in report["install_zip"]["members"]
                if row["name"].endswith("/overlay.json")
            ),
        )
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_release_candidate(
                self.root / "translation" / "terms",
                self.lock_path,
                self.root,
                source_sha,
                output_dir,
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
                footprint_report=report_path,
            )
        (self.root / "LICENSE").write_text("changed license\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exact clean checked-out source"):
            build_release_candidate(
                self.root / "translation" / "terms",
                self.lock_path,
                self.root,
                source_sha,
                self.root / "dirty-release",
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
                footprint_report=self.root / "dirty-report.json",
            )

    def test_release_reuse_rejects_before_changing_completed_generation(self) -> None:
        output_dir = self.root / "release"
        build_release_candidate(
            self.root / "translation" / "terms",
            self.lock_path,
            self.root,
            "old123",
            output_dir,
            release_tag="peglin-ko-v1.0.0-rc.1",
            plugin_source_inputs=self.plugin_inputs,
        )
        original_files = {path.name: path.read_bytes() for path in output_dir.iterdir()}
        csv_path = self.root / "translation" / "terms" / "general.csv"
        csv_path.write_text(
            csv_path.read_text(encoding="utf-8").replace("피해 {0}", "공격 {0}"), encoding="utf-8"
        )
        license_path = output_dir / "LICENSE"
        original_replace = os.replace

        def fail_license_replace(source: Path, destination: Path) -> None:
            if destination == license_path:
                raise OSError("injected license replacement failure")
            original_replace(source, destination)

        with patch.object(atomic_write.os, "replace", side_effect=fail_license_replace):
            with self.assertRaisesRegex(FileExistsError, "already exists"):
                build_release_candidate(
                    self.root / "translation" / "terms",
                    self.lock_path,
                    self.root,
                    "new456",
                    output_dir,
                    release_tag="peglin-ko-v1.0.0-rc.1",
                    plugin_source_inputs=self.plugin_inputs,
                )
        self.assertEqual(
            original_files, {path.name: path.read_bytes() for path in output_dir.iterdir()}
        )

    def test_release_failed_writes_leave_no_completion_marker_and_retry_uses_new_path(self) -> None:
        original_replace = os.replace
        for failed_name in ("LICENSE", "SHA256SUMS.txt"):
            with self.subTest(failed_name=failed_name):
                output_dir = self.root / f"failed-{failed_name}"

                def fail_selected_replace(source: Path, destination: Path) -> None:
                    if destination == output_dir / failed_name:
                        raise OSError("injected release write failure")
                    original_replace(source, destination)

                with patch.object(atomic_write.os, "replace", side_effect=fail_selected_replace):
                    with self.assertRaisesRegex(OSError, "injected release write failure"):
                        build_release_candidate(
                            self.root / "translation" / "terms",
                            self.lock_path,
                            self.root,
                            "a" * 40,
                            output_dir,
                            release_tag="peglin-ko-v1.0.0-rc.1",
                            plugin_source_inputs=self.plugin_inputs,
                        )
                self.assertTrue(output_dir.is_dir())
                self.assertFalse((output_dir / "SHA256SUMS.txt").exists())
                self.assertEqual([], list(output_dir.glob(".*.tmp")))
                if failed_name == "LICENSE":
                    self.assertFalse((output_dir / "release-manifest.json").exists())
                else:
                    self.assertTrue((output_dir / "release-manifest.json").exists())
                verifier = (
                    Path(__file__).resolve().parents[1]
                    / ".github/scripts/verify_release_artifacts.py"
                )
                environment = os.environ | {
                    "RELEASE_DIR": str(output_dir),
                    "SOURCE_SHA": "a" * 40,
                    "RELEASE_TAG": "peglin-ko-v1.0.0-rc.1",
                    "GITHUB_OUTPUT": str(self.root / f"verification-output-{failed_name}"),
                }
                rejected = subprocess.run(
                    [os.sys.executable, str(verifier)],
                    env=environment,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(0, rejected.returncode)
                self.assertFalse((self.root / f"verification-output-{failed_name}").exists())
                with self.assertRaisesRegex(FileExistsError, "already exists"):
                    build_release_candidate(
                        self.root / "translation" / "terms",
                        self.lock_path,
                        self.root,
                        "a" * 40,
                        output_dir,
                        release_tag="peglin-ko-v1.0.0-rc.1",
                        plugin_source_inputs=self.plugin_inputs,
                    )
                retry = self.root / f"retry-{failed_name}"
                build_release_candidate(
                    self.root / "translation" / "terms",
                    self.lock_path,
                    self.root,
                    "a" * 40,
                    retry,
                    release_tag="peglin-ko-v1.0.0-rc.1",
                    plugin_source_inputs=self.plugin_inputs,
                )
                self.assertEqual(7, len(list(retry.iterdir())))
                self.assertTrue((retry / "SHA256SUMS.txt").is_file())
                accepted = subprocess.run(
                    [os.sys.executable, str(verifier)],
                    env=environment | {"RELEASE_DIR": str(retry)},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(0, accepted.returncode, accepted.stderr)

    def test_stable_and_rc_preserve_the_same_draft_catalog(self) -> None:
        outputs = []
        for suffix, channel in (("", "정식판"), ("-rc.1", "시험판")):
            with self.subTest(channel=channel):
                root = self.root / channel
                paths = build_release_candidate(
                    self.root / "translation/terms",
                    self.lock_path,
                    self.root,
                    "a" * 40,
                    root,
                    release_tag="peglin-ko-v1.0.0" + suffix,
                    plugin_source_inputs=self.plugin_inputs,
                )
                manifest = json.loads(paths["releaseManifest"].read_bytes())
                self.assertIs(manifest["prerelease"], bool(suffix))
                self.assertEqual("draft", manifest["status"])
                notes = (root / "release-notes.md").read_text()
                self.assertIn(f"비공식 한국어 패치 v1.0.0{suffix} {channel}", notes)
                self.assertIn("게임 내 검수 승인 0개, 초안 1개", notes)
                self.assertNotIn("This prerelease", notes)
                entry = json.loads(paths["overlay"].read_bytes())["terms"]["Damage"]
                self.assertEqual("draft", entry["status"])
                self.assertNotIn("reviewedBuildId", entry)
                outputs.append((paths["overlay"].read_bytes(), paths["candidate"].read_bytes()))
        self.assertEqual(outputs[0], outputs[1])

    def test_release_rejects_invalid_status_and_destination_race_before_writing(self) -> None:
        output_dir = self.root / "release"
        csv_path = self.root / "translation/terms/general.csv"
        original = csv_path.read_text()
        csv_path.write_text(original.replace(",draft,", ",stable,"))
        with self.assertRaisesRegex(ValueError, "INVALID_OVERRIDE_STATUS"):
            build_release_candidate(
                self.root / "translation/terms",
                self.lock_path,
                self.root,
                "a" * 40,
                output_dir,
                release_tag="peglin-ko-v1.0.0",
                plugin_source_inputs=self.plugin_inputs,
            )
        self.assertFalse(output_dir.exists())
        csv_path.write_text(original)

        original_read = patching.read_translation_snapshot

        def race_after_preflight(path: Path) -> tuple[dict[str, dict[str, str]], set[str]]:
            output_dir.mkdir()
            (output_dir / "other-owner.txt").write_text("preserve", encoding="utf-8")
            return original_read(path)

        with patch.object(patching, "read_translation_snapshot", side_effect=race_after_preflight):
            with self.assertRaises(FileExistsError):
                build_release_candidate(
                    self.root / "translation" / "terms",
                    self.lock_path,
                    self.root,
                    "a" * 40,
                    output_dir,
                    release_tag="peglin-ko-v1.0.0-rc.1",
                    plugin_source_inputs=self.plugin_inputs,
                )
        self.assertEqual("preserve", (output_dir / "other-owner.txt").read_text(encoding="utf-8"))

    def test_incomplete_text_and_stale_review_metadata_stop_public_outputs(self) -> None:
        terms = self.root / "translation/terms"
        csv_path = terms / "general.csv"
        original = csv_path.read_text()
        for text, status, build, diagnostic in (
            ("Damage {0}", "draft", "", "UNREVIEWED_TRANSLATION_TEXT"),
            ("피해 Ｄａｍａｇｅ {0}", "draft", "", "UNREVIEWED_TRANSLATION_TEXT"),
            ("{0}", "approved", "123", "UNREVIEWED_TRANSLATION_TEXT"),
            ("피해 {0}", "draft", "123", "DRAFT_REVIEWED_BUILD"),
            ("피해 {0}", "approved", "", "OVERRIDE_BUILD_UNBOUND"),
            ("피해 {0}", "approved", "124", "OVERRIDE_BUILD_MISMATCH"),
        ):
            with self.subTest(text=text, status=status, build=build):
                csv_path.write_text(
                    original.replace("피해 {0},draft,,", f"{text},{status},{build},")
                )
                summary, issues = lint_overrides(terms)
                self.assertEqual(1, summary["errors"])
                self.assertEqual([(diagnostic, "Damage")], [(i.code, i.term) for i in issues])
                with self.assertRaisesRegex(ValueError, diagnostic):
                    create_locked_overlay_patch(terms, self.lock, self.root / "overlay.json")
                with self.assertRaisesRegex(ValueError, diagnostic):
                    build_release_candidate(
                        terms,
                        self.lock_path,
                        self.root,
                        "abc123",
                        self.root / "release",
                        release_tag="peglin-ko-v1.0.0-rc.1",
                        plugin_source_inputs=self.plugin_inputs,
                    )
                self.assertFalse((self.root / "overlay.json").exists())
                self.assertFalse((self.root / "release").exists())

    def test_complete_catalog_can_still_have_pending_in_game_reviews(self) -> None:
        terms = self.root / "translation/terms"
        self.lock["sourceRowCount"] = 3
        self.lock["translationCount"] = 2
        self.lock["terms"]["Attack"] = self.lock["terms"]["Damage"].copy()
        self._write_lock()
        with (terms / "general.csv").open("a") as stream:
            stream.write("Attack,공격 {0},approved,123,\n")
        summary, issues = lint_overrides(terms)
        self.assertEqual([], issues)
        self.assertEqual(
            (2, 2, 1, 1),
            tuple(summary[k] for k in ("lockedTerms", "overrides", "draft", "approved")),
        )
        paths = build_release_candidate(
            terms,
            self.lock_path,
            self.root,
            "abc123",
            self.root / "release",
            release_tag="peglin-ko-v1.0.0",
            plugin_source_inputs=self.plugin_inputs,
        )
        notes = (self.root / "release/release-notes.md").read_text()
        self.assertIn("비공식 한국어 패치 v1.0.0 정식판", notes)
        self.assertIn("원본 번역 표의 3개 항목", notes)
        self.assertIn("번역 대상 2개를 모두 수록했습니다", notes)
        self.assertIn("게임 내 검수 승인 1개, 초안 1개", notes)
        with zipfile.ZipFile(paths["candidate"]) as archive:
            self.assertIn("검수 승인 1개, 초안 1개", archive.read("README.md").decode())

    def test_locked_overlay_rejects_escaped_and_unmatched_placeholder_braces(self) -> None:
        terms = self.root / "translation" / "terms"
        csv_path = terms / "general.csv"
        original = csv_path.read_text(encoding="utf-8")
        output = self.root / "overlay.json"
        for invalid in ("{{0}}", "{0}}", "{{0}", "}{0}{"):
            with self.subTest(translation=invalid):
                csv_path.write_text(original.replace("{0}", invalid), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, r"PROTECTED_TOKEN_MISMATCH \[Damage\]"):
                    create_locked_overlay_patch(terms, self.lock, output)
                self.assertFalse(output.exists())

        csv_path.write_text(original.replace("피해 {0}", "{0} 피해"), encoding="utf-8")
        overlay = create_locked_overlay_patch(terms, self.lock, output)
        self.assertEqual("{0} 피해", overlay["terms"]["Damage"]["translation"])

    def test_locked_outputs_keep_the_validated_translation_when_the_csv_changes(self) -> None:
        terms = self.root / "translation" / "terms"
        csv_path = terms / "general.csv"
        original = csv_path.read_text(encoding="utf-8")
        changed = original.replace("피해 {0}", "공격")
        original_open = Path.open

        def edit_during_read(path: Path, *args: object, **kwargs: object):
            if path == csv_path:
                with original_open(path, encoding="utf-8") as stream:
                    contents = stream.read()
                with original_open(path, "w", encoding="utf-8") as stream:
                    stream.write(changed)
                return io.StringIO(contents)
            return original_open(path, *args, **kwargs)

        standalone = self.root / "overlay.json"
        with patch.object(Path, "open", autospec=True, side_effect=edit_during_read):
            create_locked_overlay_patch(terms, self.lock, standalone)
        self.assertEqual(changed, csv_path.read_text(encoding="utf-8"))
        overlay = json.loads(standalone.read_bytes())
        self.assertEqual("피해 {0}", overlay["terms"]["Damage"]["translation"])

        csv_path.write_text(original, encoding="utf-8")
        with patch.object(Path, "open", autospec=True, side_effect=edit_during_read):
            paths = build_release_candidate(
                terms,
                self.lock_path,
                self.root,
                "a" * 40,
                self.root / "release",
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
            )
        self.assertEqual(changed, csv_path.read_text(encoding="utf-8"))
        self.assertEqual(standalone.read_bytes(), paths["overlay"].read_bytes())
        with zipfile.ZipFile(paths["candidate"]) as archive:
            packaged = archive.read("BepInEx/plugins/PeglinKoreanRevised/overlay.json")
        self.assertEqual(standalone.read_bytes(), packaged)
        manifest = json.loads(paths["releaseManifest"].read_bytes())
        self.assertEqual("draft", manifest["status"])
        self.assertEqual(
            hashlib.sha256(packaged).hexdigest(), manifest["artifacts"][paths["overlay"].name]
        )

    def test_locked_outputs_stay_outside_the_contribution_directory(self) -> None:
        terms = self.root / "translation" / "terms"
        with self.assertRaisesRegex(ValueError, "outside the contribution CSV directory"):
            create_locked_overlay_patch(terms, self.lock, terms / "overlay.json")
        self.assertFalse((terms / "overlay.json").exists())
        with self.assertRaisesRegex(ValueError, "outside the contribution CSV directory"):
            build_release_candidate(
                terms,
                self.lock_path,
                self.root,
                "a" * 40,
                terms / "release",
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
            )
        self.assertFalse((terms / "release").exists())

    def test_locked_overlay_rejects_an_unreferenced_header_only_csv(self) -> None:
        terms = self.root / "translation" / "terms"
        (terms / "extra.csv").write_text(",".join(TRANSLATION_FIELDS) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "extra.csv"):
            create_locked_overlay_patch(terms, self.lock, self.root / "overlay.json")

    def test_invalid_package_build_id_does_not_create_release_output(self) -> None:
        self.lock["steamBuildId"] = "invalid build"
        self._write_lock()
        output = self.root / "release"
        with self.assertRaisesRegex(ValueError, "steamBuildId"):
            build_release_candidate(
                self.root / "translation" / "terms",
                self.lock_path,
                self.root,
                "a" * 40,
                output,
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
            )
        self.assertFalse(output.exists())

    def test_locked_overlay_fsync_failure_keeps_existing_destination(self) -> None:
        overlay_path = self.root / "output" / "overlay.json"
        overlay_path.parent.mkdir()
        overlay_path.write_bytes(b"previous overlay")
        with patch.object(
            atomic_write.os, "fsync", side_effect=OSError("injected overlay sync failure")
        ):
            with self.assertRaisesRegex(OSError, "injected overlay sync failure"):
                create_locked_overlay_patch(
                    self.root / "translation" / "terms", self.lock, overlay_path
                )
        self.assertEqual(b"previous overlay", overlay_path.read_bytes())
        self.assertEqual([], list(overlay_path.parent.glob(".overlay.json.*.tmp")))

    def test_source_lock_rejects_unregistered_root_field(self) -> None:
        self.lock["sourceTextDump"] = "proprietary source text"
        self._write_lock()
        with self.assertRaisesRegex(ValueError, "root fields"):
            read_source_lock(self.lock_path)

    def test_source_lock_rejects_category_and_file_mismatch(self) -> None:
        for field, value, expected_message in (
            ("category", "Menu", "category"),
            ("file", "menu.csv", "CSV file"),
        ):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.lock)
                changed["terms"]["Damage"][field] = value
                self.lock_path.write_text(
                    json.dumps(changed, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(ValueError, expected_message):
                    read_source_lock(self.lock_path)

    def test_release_rejects_plugin_version_mismatch(self) -> None:
        self.lock["runtime"]["pluginVersion"] = "0.1.3"
        self._write_lock()
        with self.assertRaisesRegex(ValueError, "pluginVersion"):
            build_release_candidate(
                self.root / "translation" / "terms",
                self.lock_path,
                self.root,
                "abc123",
                self.root / "release",
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
            )

    def test_release_rejects_tracked_plugin_drift(self) -> None:
        (self.root / "runtime" / "PeglinKoreanRevised.dll").write_bytes(b"changed-plugin")
        with self.assertRaisesRegex(ValueError, "plugin hash"):
            build_release_candidate(
                self.root / "translation" / "terms",
                self.lock_path,
                self.root,
                "abc123",
                self.root / "release",
                release_tag="peglin-ko-v1.0.0-rc.1",
                plugin_source_inputs=self.plugin_inputs,
            )

    def test_repository_source_lock_contains_only_safe_term_metadata(self) -> None:
        repository_root = Path(__file__).resolve().parents[1]
        lock = json.loads(
            (repository_root / "translation" / "source-lock.json").read_text(encoding="utf-8")
        )
        self.assertEqual(1899, len(lock["terms"]))
        for metadata in lock["terms"].values():
            self.assertEqual(
                {"category", "file", "sourceFingerprint", "protectedTokens"},
                set(metadata),
            )
        serialized = json.dumps(lock, ensure_ascii=False)
        for forbidden in ("English", "OfficialKorean", "DevNotes", "I2Description", "assetPath"):
            self.assertNotIn(f'"{forbidden}"', serialized)


if __name__ == "__main__":
    unittest.main()
