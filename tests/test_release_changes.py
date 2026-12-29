"""Offline comparisons using public-format release metadata and synthetic wording."""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from test_release_artifact_verifier import SOURCE_SHA, STANDALONE, ReleaseFixture

from peglin_l10n.release_changes import compare_release

with patch.object(
    sys, "path", [str(Path(__file__).resolve().parents[1] / ".github/scripts"), *sys.path]
):
    import prepare_release_comparison as prepare

TAG = "peglin-ko-v1.0.1"
CURRENT_SHA = "c" * 40
CUTOFF = "2026-12-29T00:00:00Z"
RUN = {
    "id": 17,
    "event": "push",
    "head_sha": CURRENT_SHA,
    "head_branch": TAG,
    "created_at": CUTOFF,
    "run_started_at": "2027-01-02T00:00:00Z",
}


def published(tag: str, identifier: int = 1, when: str = CUTOFF) -> dict:
    return {
        "id": identifier,
        "tag_name": tag,
        "published_at": when,
        "draft": False,
        "prerelease": "-rc." in tag,
        "target_commitish": SOURCE_SHA,
        "immutable": True,
    }


class PreviousReleaseTests(unittest.TestCase):
    def test_publication_order_across_pages_excludes_draft_self_later_and_legacy(self):
        stable = published("peglin-ko-v1.0.0", 25)
        rc = published("peglin-ko-v1.0.1-rc.2", 30)
        ignored = [
            {**published("peglin-ko-v1.0.1-rc.3", 50), "draft": True, "published_at": None},
            published(TAG, 80),
            published("peglin-ko-v2.0.0", 90, "2026-12-29T00:00:01Z"),
            published("peglin-ko-old", 100),
        ]
        cutoff = datetime.fromisoformat(CUTOFF)
        self.assertIsNone(prepare.previous_release([ignored], TAG, cutoff))
        for pages in ([[stable, *ignored], [rc]], [[rc], [stable, *ignored]]):
            self.assertEqual(rc, prepare.previous_release(pages, TAG, cutoff))
        stable["published_at"] = "2026-12-28T23:59:59Z"
        rc["published_at"] = "2026-12-28T20:00:00Z"
        self.assertEqual(stable, prepare.previous_release([[rc, stable]], TAG, cutoff))

    def test_run_mismatch_and_malformed_pages_cannot_disable_comparison(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(prepare, "github_api", return_value=RUN),
        ):
            with self.assertRaisesRegex(ValueError, "workflow run"):
                prepare.prepare("owner/repo", TAG, SOURCE_SHA, 17, Path(tmp))
        with self.assertRaisesRegex(ValueError, "invalid release list"):
            prepare.previous_release([{}], TAG, datetime.fromisoformat(CUTOFF))

    def test_only_digest_checked_public_assets_are_staged(self):
        old = published("peglin-ko-v1.0.0")
        manifest = json.dumps(
            {"releaseTag": old["tag_name"], "sourceRevision": SOURCE_SHA}
        ).encode()
        payloads = [manifest, b'{"terms":{}}']
        old["assets"] = [
            {
                "id": i,
                "name": name,
                "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                "size": len(data),
            }
            for i, (name, data) in enumerate(
                zip(("release-manifest.json", STANDALONE), payloads), start=1
            )
        ]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                prepare,
                "github_api",
                side_effect=[
                    RUN,
                    [[old, published("peglin-ko-v2.0.0", 2, "2026-12-30T00:00:00Z")]],
                ],
            ) as api,
            patch.object(
                prepare, "resolve_annotated_release_tag", return_value=("a" * 40, SOURCE_SHA)
            ) as resolve,
            patch.object(
                prepare.subprocess,
                "run",
                side_effect=[subprocess.CompletedProcess([], 0, b) for b in payloads],
            ) as run,
        ):
            directory = prepare.prepare("owner/repo", TAG, CURRENT_SHA, 17, Path(tmp))
            self.assertEqual(api.call_args_list[0].args, ("owner/repo", "actions/runs/17"))
            api.assert_called_with("owner/repo", "releases?per_page=100", paginate=True)
            resolve.assert_called_once_with("owner/repo", old["tag_name"], SOURCE_SHA)
            self.assertEqual(2, run.call_count)
            self.assertEqual(
                {a["name"] for a in old["assets"]}, {p.name for p in directory.iterdir()}
            )
            for asset, data in zip(old["assets"], payloads):
                self.assertEqual(data, (directory / asset["name"]).read_bytes())
                self.assertEqual(
                    f"repos/owner/repo/releases/assets/{asset['id']}",
                    run.call_args_list[asset["id"] - 1].args[0][-1],
                )

    def test_bad_download_and_unbound_tag_cannot_silently_become_first_release(self):
        asset = {"id": 1, "size": 1, "digest": "sha256:" + "a" * 64}
        with patch.object(
            prepare.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"x")
        ):
            with self.assertRaisesRegex(ValueError, "digest disagrees"):
                prepare.download("owner/repo", asset)
        old = published("peglin-ko-v1.0.0")
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(prepare, "github_api", side_effect=[RUN, [[old]]]),
            patch.object(prepare, "resolve_annotated_release_tag", return_value=None),
            patch.object(prepare, "download") as download,
        ):
            with self.assertRaisesRegex(ValueError, "annotated tag"):
                prepare.prepare("owner/repo", TAG, CURRENT_SHA, 17, Path(tmp))
            download.assert_not_called()
            self.assertEqual([], list(Path(tmp).iterdir()))


class KoreanComparisonTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.old = ReleaseFixture(self.root, prerelease=False)
        self.old.overlay["schemaVersion"] = 1
        self.old.seal()
        self.lock = {**self.old.manifest["source"], "runtime": self.old.manifest["runtime"].copy()}
        self.new = copy.deepcopy(self.old.overlay)

    def summary(self):
        return compare_release(self.root, TAG, self.lock, self.new)

    def test_compares_by_key_and_only_prints_safe_current_names(self):
        old = self.old.overlay["terms"]
        row = old.pop("Test")
        for key in (
            "Menu/Controls/A",
            "Statuses/a_desc",
            "Statuses/a_name",
            "Relics/b_name",
            "Relics/b_desc",
            "Dialogue System/Secret",
        ):
            old[key] = {**row, "translation": "private-markup [link](https://example.invalid)"}
        old["Statuses/a_name"]["translation"] = "감염"
        self.old.manifest["translationCount"] = len(old)
        self.old.seal()
        new = self.new["terms"] = copy.deepcopy(old)
        del new["Dialogue System/Secret"]
        for key in ("Menu/Controls/A", "Statuses/a_desc", "Relics/b_desc", "Orbs/New"):
            new[key] = {**row, "translation": "새로운 문구"}
        text = self.summary()
        self.assertIn("이전 정식판 v1.0.0", text)
        self.assertIn("한국어 문구 **3개**", text)
        self.assertIn("상태 효과 1개", text)
        self.assertIn("조작 안내 1개", text)
        self.assertIn("‘감염’", text)
        self.assertIn("**1개**를 추가했습니다. (구슬 1개)", text)
        self.assertIn("**1개**를 제외했습니다. (대화 1개)", text)
        for secret in ("private-markup", "example.invalid", "Secret", "Statuses/", "새로운 문구"):
            self.assertNotIn(secret, text)
        self.new["terms"] = dict(reversed(list(new.items())))
        self.assertEqual(text, self.summary())

    def test_only_review_metadata_changed(self):
        self.new["terms"]["Test"]["status"] = "approved"
        text = self.summary()
        self.assertIn("문구는 이전 버전과 같습니다", text)
        self.assertIn("게임 내 검수를 마쳤습니다", text)
        self.assertNotIn("수정했습니다", text)

    def test_build_and_plugin_use_actual_hashes(self):
        self.assertIn("빌드와 플러그인은 그대로", self.summary())
        self.lock["runtime"]["sha256"] = "0" * 64
        self.assertIn("플러그인이 바뀌었습니다", self.summary())
        self.lock["assemblyCSharpSha256"] = "1" * 64
        self.assertIn("지원하는 게임 파일이 바뀌었습니다", self.summary())
        self.lock["steamBuildId"] = "456"
        self.assertIn("`123`에서 `456`", self.summary())

    def test_corrupt_previous_data_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "identity"):
            compare_release(self.root, self.old.tag, self.lock, self.new)
        path = self.root / STANDALONE
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "disagree"):
            self.summary()
        self.old.manifest["translationCount"] = 2
        self.old.seal()
        with self.assertRaisesRegex(ValueError, "disagree"):
            self.summary()
