"""Build a private draft from source-bound edits and the retained runtime."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from collections import Counter
from pathlib import Path
from typing import Any

from .candidate import package_local_candidate, validate_package_build_id
from .extract import ExtractionError, _make_csv_rows, _steam_build_id, load_installation
from .fingerprints import source_fingerprint
from .source_lock import read_source_lock, sha256_file, validate_runtime_provenance
from .validation import locked_translation_tokens, markup_is_balanced, protected_tokens

_MAX_EDIT_BYTES = 1024 * 1024


class LocalCandidateError(ValueError):
    """A diagnostic safe to show without exposing input paths or values."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for name, value in pairs:
        if name in fields:
            raise LocalCandidateError("The edit JSON contains a duplicate term or field.")
        fields[name] = value
    return fields


def _read_edits(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        raise LocalCandidateError("The edit input must be a regular UTF-8 JSON file.")
    with path.open("rb") as stream:
        contents = stream.read(_MAX_EDIT_BYTES + 1)
    if len(contents) > _MAX_EDIT_BYTES:
        raise LocalCandidateError("The edit file exceeds 1 MiB.")
    try:
        edits = json.loads(contents.decode("utf-8"), object_pairs_hook=_unique_object)
    except LocalCandidateError:
        raise
    except (ValueError, RecursionError):
        raise LocalCandidateError("The edit file must contain valid UTF-8 JSON.") from None
    if not isinstance(edits, dict):
        raise LocalCandidateError("The edit file must contain a JSON object keyed by term.")
    for entry in edits.values():
        if (
            not isinstance(entry, dict)
            or set(entry) != {"translation", "sourceFingerprint"}
            or not isinstance(entry["translation"], str)
            or not entry["translation"].strip()
            or not isinstance(entry["sourceFingerprint"], str)
        ):
            raise LocalCandidateError(
                "Each edit must contain a nonblank translation and a sourceFingerprint."
            )
        try:
            entry["translation"].encode("utf-8")
        except UnicodeError:
            raise LocalCandidateError("An edit contains invalid Unicode.") from None
    return edits


def _verify_installed_files(game_root: Path, lock: dict[str, Any]) -> None:
    data_dir = game_root / "Peglin_Data"
    if (
        _steam_build_id(game_root) != lock["steamBuildId"]
        or sha256_file(data_dir / "resources.assets") != lock["resourcesAssetsSha256"]
        or sha256_file(data_dir / "Managed" / "Assembly-CSharp.dll") != lock["assemblyCSharpSha256"]
    ):
        raise LocalCandidateError("The installed Steam build or game files do not match the lock.")


def _local_terms(
    edits: dict[str, dict[str, str]], game_root: Path, lock: dict[str, Any]
) -> dict[str, dict[str, str]]:
    try:
        data = load_installation(game_root)
        source_rows = _make_csv_rows(data.table)
    except (ExtractionError, StopIteration):
        raise LocalCandidateError(
            "Could not read the installed I2 table. Check the game and the extract extra."
        ) from None
    if (
        data.build_id != lock["steamBuildId"]
        or data.unity_version != lock["unityVersion"]
        or data.asset_sha256 != lock["resourcesAssetsSha256"]
        or len(source_rows) != lock["sourceRowCount"]
    ):
        raise LocalCandidateError("The installed I2 source identity does not match the lock.")
    rows = {row["Term"]: row for row in source_rows}
    if len(rows) != len(source_rows):
        raise LocalCandidateError("The installed I2 table contains a duplicate term.")

    terms = {}
    for key, edit in sorted(edits.items()):
        row = rows.get(key)
        metadata = lock["terms"].get(key)
        if row is None or metadata is None or not row["English"].strip():
            raise LocalCandidateError("An edit does not identify a supported locked term.")
        fingerprint = source_fingerprint(row)
        if not fingerprint == metadata["sourceFingerprint"] == edit["sourceFingerprint"]:
            raise LocalCandidateError(
                "An edit's source fingerprint does not match the lock and I2."
            )
        translation = edit["translation"]
        if translation == row["OfficialKorean"]:
            continue
        expected = locked_translation_tokens(
            metadata["protectedTokens"], key, lock["steamBuildId"], fingerprint
        )
        if Counter(protected_tokens(translation)) != expected:
            raise LocalCandidateError("An edit changes locked protected tokens.")
        if not markup_is_balanced(translation):
            raise LocalCandidateError("An edit has unbalanced markup.")
        terms[key] = {
            "translation": translation,
            "status": "draft",
            "sourceFingerprint": fingerprint,
        }
    return terms


def _private_archive_path(
    output_dir: Path, game_root: Path, project_root: Path, edits_path: Path, lock: dict[str, Any]
) -> Path:
    if os.name != "posix":
        raise LocalCandidateError("Local candidate generation requires POSIX file permissions.")
    output_dir = output_dir.expanduser().resolve()
    if output_dir.is_relative_to(game_root) or output_dir.is_relative_to(project_root):
        raise LocalCandidateError("Choose an output directory outside the game and checkout.")
    try:
        directory = output_dir.stat()
    except FileNotFoundError:
        raise LocalCandidateError(
            "Create an owner-private output directory first (mode 0700)."
        ) from None
    if (
        not stat.S_ISDIR(directory.st_mode)
        or directory.st_uid != os.geteuid()
        or directory.st_mode & 0o077
    ):
        raise LocalCandidateError("The output directory must be owner-private (mode 0700).")

    build_id = lock["steamBuildId"]
    validate_package_build_id(build_id)
    asset_prefix = lock["resourcesAssetsSha256"][:8]
    archive = output_dir / f"PeglinKoreanRevised-local-{build_id}-{asset_prefix}.zip"
    if archive == edits_path:
        raise LocalCandidateError("The archive would replace the edit input.")
    try:
        existing = archive.lstat()
    except FileNotFoundError:
        return archive
    if not stat.S_ISREG(existing.st_mode) or existing.st_uid != os.geteuid():
        raise LocalCandidateError("The existing archive must be a regular file you own.")
    if os.path.samestat(existing, edits_path.stat()):
        raise LocalCandidateError("The archive would replace a link to the edit input.")
    return archive


def build_local_candidate(
    game_root: Path, edits_path: Path, output_dir: Path, project_root: Path
) -> Path | None:
    """Read permitted sparse edits and write a private ZIP only for changed terms."""

    edits_path = edits_path.expanduser().resolve()
    edits = _read_edits(edits_path)
    if not edits:
        return None

    game_root = game_root.expanduser().resolve()
    project_root = project_root.resolve()
    lock = read_source_lock(project_root / "translation" / "source-lock.json")
    _verify_installed_files(game_root, lock)
    terms = _local_terms(edits, game_root, lock)
    if not terms:
        return None

    try:
        runtime = validate_runtime_provenance(project_root, lock)
        plugin_bytes = runtime.read_bytes()
    except (OSError, ValueError):
        raise LocalCandidateError(
            "The retained checkout plugin does not match the source lock."
        ) from None
    if hashlib.sha256(plugin_bytes).hexdigest() != lock["runtime"]["sha256"]:
        raise LocalCandidateError("The retained plugin bytes changed after provenance validation.")
    _verify_installed_files(game_root, lock)
    archive = _private_archive_path(output_dir, game_root, project_root, edits_path, lock)
    overlay = {
        "schemaVersion": 1,
        "kind": "peglin-korean-overlay",
        "game": "Peglin",
        "language": "ko",
        "status": "draft",
        "source": {
            "steamAppId": lock["steamAppId"],
            "steamBuildId": lock["steamBuildId"],
            "unityVersion": lock["unityVersion"],
            "assetSha256": lock["resourcesAssetsSha256"],
        },
        "terms": terms,
    }
    package_local_candidate(
        archive,
        overlay,
        plugin_bytes,
        lock["assemblyCSharpSha256"],
        project_root,
        lock["runtime"]["pluginVersion"],
    )
    return archive
