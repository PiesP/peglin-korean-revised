"""Compare public release payloads without exposing source text or maintainer notes."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .candidate import _read_overlay, validate_package_build_id
from .release_tag import is_prerelease_tag, is_release_tag
from .source_lock import SHA256_PATTERN

_CATEGORIES = {
    "Achievements": "도전 과제",
    "Assets": "글꼴 설정",
    "Challenges": "도전 모드",
    "Classes": "직업",
    "Cruciball": "크루시볼",
    "Dialogue System": "대화",
    "Enemies": "괴물 도감",
    "Menu": "메뉴",
    "Orbs": "구슬",
    "Relics": "유물",
    "Statuses": "상태 효과",
    "Trading Cards": "트레이딩 카드",
    "Tutorial": "튜토리얼",
}


def _category(key: str) -> str:
    if key.startswith("Menu/Controls/"):
        return "조작 안내"
    return _CATEGORIES.get(key.partition("/")[0], "기타")


def _breakdown(keys: set[str]) -> str:
    counts = Counter(_category(key) for key in keys)
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    labels = [f"{name} {count:,}개" for name, count in ranked[:5]]
    if len(ranked) > 5:
        labels.append(f"그 외 {sum(count for _, count in ranked[5:]):,}개")
    return ", ".join(labels)


def _examples(edited: set[str], current: dict[str, Any]) -> str:
    # Use only short names from the current public catalog. Never quote previous
    # text, rich markup, raw IDs or contributor comments in published Markdown.
    names = set()
    for key in edited:
        if key.startswith(("Statuses/", "Orbs/", "Relics/", "Enemies/")) and key.endswith("_desc"):
            name = current.get(key.removesuffix("_desc") + "_name", {}).get("translation", "")
            if re.fullmatch(r"[가-힣]+(?: [가-힣]+)*", name) and len(name) <= 16:
                names.add(name)
    return ", ".join(f"‘{name}’" for name in sorted(names)[:3])


def _read_previous(directory: Path, current_tag: str) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest = json.loads((directory / "release-manifest.json").read_bytes())
    if not isinstance(manifest, dict):
        raise ValueError("Invalid previous release manifest.")
    tag = manifest.get("releaseTag")
    revision = manifest.get("sourceRevision")
    source = manifest.get("source")
    runtime = manifest.get("runtime")
    if (
        manifest.get("schemaVersion") != 2
        or manifest.get("kind") != "peglin-korean-release-provenance"
        or manifest.get("game") != "Peglin"
        or manifest.get("steamAppId") != "1296610"
        or manifest.get("language") != "ko"
        or not isinstance(tag, str)
        or not is_release_tag(tag)
        or tag == current_tag
        or manifest.get("prerelease") is not is_prerelease_tag(tag)
        or not isinstance(source, dict)
        or not isinstance(runtime, dict)
        or not isinstance(manifest.get("artifacts"), dict)
        or not isinstance(revision, str)
        or not re.fullmatch("[a-f0-9]{40}", revision)
    ):
        raise ValueError("Invalid previous release identity.")
    build = source.get("steamBuildId")
    validate_package_build_id(build)
    asset_hash = source.get("resourcesAssetsSha256")
    for digest in (asset_hash, source.get("assemblyCSharpSha256"), runtime.get("sha256")):
        if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
            raise ValueError("Invalid previous release file hash.")
    filename = f"peglin-ko-{build}-{asset_hash[:8]}.json"
    overlay, raw = _read_overlay(directory / filename)
    if (
        manifest["artifacts"].get(filename) != hashlib.sha256(raw).hexdigest()
        or type(manifest.get("translationCount")) is not int
        or len(overlay["terms"]) != manifest["translationCount"]
        or overlay["status"] != manifest.get("status")
        or overlay["source"]["steamBuildId"] != build
        or overlay["source"]["assetSha256"] != asset_hash
        or overlay["source"]["unityVersion"] != source.get("unityVersion")
    ):
        raise ValueError("Previous release manifest and translation overlay disagree.")
    statuses = [row.get("status") for row in overlay["terms"].values()]
    if any(status not in ("draft", "approved") for status in statuses) or (
        ("draft" in statuses) != (overlay["status"] == "draft")
    ):
        raise ValueError("Invalid previous translation review status.")
    return manifest, overlay


def compare_release(
    directory: Path, release_tag: str, source_lock: dict[str, Any], overlay: dict[str, Any]
) -> str:
    manifest, previous = _read_previous(directory, release_tag)
    tag = manifest["releaseTag"]
    version = tag.removeprefix("peglin-ko-")
    channel = "시험판" if manifest["prerelease"] else "정식판"
    url = f"https://github.com/PiesP/peglin-korean-revised/releases/tag/{tag}"
    lines = [f"비교 기준은 [이전 {channel} {version}]({url})입니다.", ""]

    old, new = previous["terms"], overlay["terms"]
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    common = new.keys() & old.keys()
    edited = {key for key in common if new[key]["translation"] != old[key]["translation"]}
    if edited:
        lines.append(f"- 한국어 문구 **{len(edited):,}개**를 수정했습니다. ({_breakdown(edited)})")
        examples = _examples(edited, new)
        if examples:
            lines.append(f"- {examples} 관련 설명이 바뀌었습니다.")
    if added:
        lines.append(f"- 번역 항목 **{len(added):,}개**를 추가했습니다. ({_breakdown(added)})")
    if removed:
        lines.append(
            f"- 번역 대상에서 **{len(removed):,}개**를 제외했습니다. ({_breakdown(removed)})"
        )
    if not (edited or added or removed):
        lines.append("- 수록한 항목과 한국어 문구는 이전 버전과 같습니다.")

    for status, message in (
        ("approved", "게임 내 검수를 마쳤습니다."),
        ("draft", "검수 상태를 초안으로 되돌렸습니다."),
    ):
        count = sum(old[key]["status"] != status and new[key]["status"] == status for key in common)
        if count:
            lines.append(f"- 기존 항목 {count:,}개는 {message}")

    source = manifest["source"]
    build = source_lock["steamBuildId"]
    plugin_changed = manifest["runtime"]["sha256"] != source_lock["runtime"]["sha256"]
    if source["steamBuildId"] != build:
        lines.append(
            f"- 지원하는 Steam 빌드가 `{source['steamBuildId']}`에서 `{build}`로 바뀌었습니다. 설치 전에 게임 버전을 확인하세요."
        )
    elif any(
        source[field] != source_lock[field]
        for field in ("resourcesAssetsSha256", "assemblyCSharpSha256")
    ):
        lines.append("- Steam 빌드 번호는 같지만 패치가 지원하는 게임 파일이 바뀌었습니다.")
    elif not plugin_changed:
        lines.append("- 지원하는 게임 빌드와 플러그인은 그대로입니다.")
        return "\n".join(lines)
    else:
        lines.append("- 지원하는 게임 빌드는 그대로입니다.")

    if plugin_changed:
        lines.append(
            "- 번역을 적용하는 플러그인이 바뀌었습니다. 기존 파일과 섞이지 않도록 패치 폴더 전체를 교체하세요."
        )
    else:
        lines.append("- 번역을 적용하는 플러그인은 이전 버전과 같습니다.")
    return "\n".join(lines)
