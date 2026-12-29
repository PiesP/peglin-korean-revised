"""Stage the preceding published patch's two public JSON files for the offline build."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from verify_release_source import github_api, resolve_annotated_release_tag

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from peglin_l10n.release_tag import is_prerelease_tag, is_release_tag  # noqa: E402


def previous_release(
    pages: list[list[dict[str, Any]]], tag: str, cutoff: datetime
) -> dict[str, Any] | None:
    # Use publication time, including RCs. IDs make same-second releases deterministic.
    if not isinstance(pages, list) or not all(isinstance(page, list) for page in pages):
        raise ValueError("GitHub returned an invalid release list.")
    candidates = []
    for page in pages:
        for release in page:
            name = release["tag_name"]
            if release["draft"] or name == tag or not is_release_tag(name):
                continue
            published = datetime.fromisoformat(release["published_at"])
            if published <= cutoff:
                candidates.append((published, release["id"], release))
    return max(candidates, key=lambda item: item[:2])[2] if candidates else None


def download(repository: str, asset: dict[str, Any]) -> bytes:
    if type(asset["id"]) is not int or not 0 < asset["size"] <= 16 * 1024 * 1024:
        raise ValueError("Invalid previous release asset identity or size.")
    data = subprocess.run(
        [
            "gh",
            "api",
            "-H",
            "Accept: application/octet-stream",
            f"repos/{repository}/releases/assets/{asset['id']}",
        ],
        check=True,
        stdout=subprocess.PIPE,
        timeout=60,
    ).stdout
    if (
        len(data) != asset["size"]
        or "sha256:" + hashlib.sha256(data).hexdigest() != asset["digest"]
    ):
        raise ValueError("Previous release asset size or digest disagrees with GitHub.")
    return data


def prepare(repository: str, tag: str, source_sha: str, run_id: int, temp: Path) -> Path | None:
    if not is_release_tag(tag) or not re.fullmatch("[a-f0-9]{40}", source_sha):
        raise ValueError("Invalid current release identity.")
    # Tag authoring can predate the push. The original run's server timestamp
    # remains stable across reruns, even if a newer release is published.
    run = github_api(repository, f"actions/runs/{run_id}")
    if (
        run["id"] != run_id
        or run["event"] != "push"
        or run["head_branch"] != tag
        or run["head_sha"] != source_sha
    ):
        raise ValueError("Release workflow run does not match the selected tag and source.")
    cutoff = datetime.fromisoformat(run["created_at"])
    previous = previous_release(
        github_api(repository, "releases?per_page=100", paginate=True), tag, cutoff
    )
    if previous is None:
        return None

    name = previous["tag_name"]
    source = previous["target_commitish"]
    if (
        previous["immutable"] is not True
        or previous["prerelease"] is not is_prerelease_tag(name)
        or not re.fullmatch("[a-f0-9]{40}", source)
        or resolve_annotated_release_tag(repository, name, source) is None
    ):
        raise ValueError("Cannot bind the previous release to its protected annotated tag.")

    assets = previous["assets"]
    manifests = [a for a in assets if a["name"] == "release-manifest.json"]
    overlays = [
        a for a in assets if re.fullmatch(r"peglin-ko-[A-Za-z0-9._-]+-[0-9a-f]{8}\.json", a["name"])
    ]
    if len(manifests) != 1 or len(overlays) != 1:
        raise ValueError("Expected one previous release manifest and one translation overlay.")
    metadata = download(repository, manifests[0])
    document = json.loads(metadata)
    if document["releaseTag"] != name or document["sourceRevision"] != source:
        raise ValueError("Previous release manifest disagrees with its published source.")
    overlay = overlays[0]
    payload = download(repository, overlay)
    root = Path(tempfile.mkdtemp(prefix="peglin-previous-", dir=temp))
    (root / "release-manifest.json").write_bytes(metadata)
    (root / overlay["name"]).write_bytes(payload)
    print(f"Comparing against {name} at {source} (release {previous['id']}).")
    return root


if __name__ == "__main__":
    directory = prepare(
        os.environ["GITHUB_REPOSITORY"],
        os.environ["RELEASE_TAG"],
        os.environ["SOURCE_SHA"],
        int(os.environ["GITHUB_RUN_ID"]),
        Path(os.environ["RUNNER_TEMP"]),
    )
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"directory={directory or ''}\n")
