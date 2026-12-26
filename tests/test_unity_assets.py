"""Synthetic Unity v22 assets for the bounded Peglin language table reader."""

from __future__ import annotations

import struct
import unittest

from peglin_l10n.extract import ExtractionError, _read_language_asset

UNITY_VERSION = "2022.3.91f2"
SCRIPT_FILE = "globalgamemanagers.assets"
LANGUAGE_NAME = "I2Languages"
SCRIPT_PATH_ID = 987
HEADER = struct.Struct(">4IB3xIQQQ")
METADATA_PREFIX = UNITY_VERSION.encode() + b"\x00" + struct.pack("<i?", 19, False)


def _string(value: str) -> bytes:
    data = value.encode()
    return struct.pack("<I", len(data)) + data + bytes(-len(data) % 4)


def _behaviour(name: str = LANGUAGE_NAME, file_id: int = 2, path_id: int = SCRIPT_PATH_ID) -> bytes:
    return struct.pack("<iqB3xiq", 0, 0, 1, file_id, path_id) + _string(name)


def _script(
    namespace: str = "I2.Loc",
    class_name: str = "LanguageSourceAsset",
    assembly: str = "Assembly-CSharp",
) -> bytes:
    return (
        _string("SyntheticScript")
        + bytes(20)
        + _string(class_name)
        + _string(namespace)
        + _string(assembly)
    )


def _asset(
    objects: list[tuple[int, int, bytes]],
    *,
    external_paths: tuple[str, ...] = (),
    script_ref: tuple[int, int] | None = None,
) -> tuple[bytes, int]:
    # Reverse the type directory to exercise object lookup by type index.
    class_ids = sorted({class_id for _, class_id, _ in objects}, reverse=True)
    metadata = bytearray(METADATA_PREFIX + struct.pack("<i", len(class_ids)))
    for class_id in class_ids:
        metadata += struct.pack("<i?h", class_id, False, 0 if class_id == 114 else -1)
        metadata += bytes(32 if class_id == 114 else 16)

    metadata += struct.pack("<i", len(objects))
    metadata += bytes(-len(metadata) % 4)
    first_object = HEADER.size + len(metadata)
    data = bytearray()
    for path_id, class_id, payload in objects:
        data += bytes(-len(data) % 8)
        metadata += struct.pack(
            "<qqIi", path_id, len(data), len(payload), class_ids.index(class_id)
        )
        data += payload

    metadata += struct.pack("<i", int(script_ref is not None))
    if script_ref is not None:
        metadata += struct.pack("<iq", *script_ref)
    metadata += struct.pack("<i", len(external_paths))
    for path in external_paths:
        metadata += b"\x00" + bytes(16) + struct.pack("<i", 0) + path.encode() + b"\x00"
    metadata += struct.pack("<i", 0) + b"\x00"  # No reference types or user data.
    data_offset = (HEADER.size + len(metadata) + 15) & ~15
    header = HEADER.pack(0, 0, 22, 0, 0, len(metadata), data_offset + len(data), data_offset, 0)
    padding = bytes(data_offset - HEADER.size - len(metadata))
    return header + metadata + padding + data, first_object


def _resources(
    behaviour: bytes, *, external: str = SCRIPT_FILE, other_path_id: int = 91
) -> tuple[bytes, int]:
    return _asset(
        [(13, 114, _behaviour("OtherObject")), (7, 49, b"decoy"), (other_path_id, 114, behaviour)],
        external_paths=("sharedassets0.assets", external),
        script_ref=(2, SCRIPT_PATH_ID),
    )


def _patched(data: bytes, offset: int, format_code: str, value: int) -> bytes:
    altered = bytearray(data)
    struct.pack_into(format_code, altered, offset, value)
    return bytes(altered)


class UnityAssetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.language_header = _behaviour()
        self.raw = self.language_header + b"synthetic payload"
        self.resources, self.first_object = _resources(self.raw)
        self.scripts, _ = _asset(
            [(10, 49, b"decoy"), (SCRIPT_PATH_ID, 115, _script())],
        )

    def test_finds_exact_object_and_external_script_using_directory(self) -> None:
        self.assertEqual(
            (UNITY_VERSION, self.raw, len(self.language_header)),
            _read_language_asset(self.resources, self.scripts),
        )

    def test_rejects_invalid_asset_metadata(self) -> None:
        cases = {
            "truncated header": self.resources[:24],
            "metadata cuts off directory": _patched(self.resources, 20, ">I", 40),
            "overlap": _patched(self.resources, self.first_object + 24 + 8, "<q", 0),
            "older serialized version": _patched(self.resources, 8, ">I", 21),
            "big endian metadata": _patched(self.resources, 16, "B", 1),
            "unsupported Unity version": self.resources.replace(
                b"2022.3.91f2\x00", b"2021.3.91f2\x00", 1
            ),
            "type tree present": _patched(
                self.resources, HEADER.size + len(METADATA_PREFIX) - 1, "B", 1
            ),
            "truncated": self.resources[:-1],
            "implausible type count": _patched(
                self.resources, HEADER.size + len(METADATA_PREFIX), "<i", 100_000
            ),
            "object outside asset": _patched(
                self.resources, self.first_object + 8, "<q", len(self.resources)
            ),
            "object type out of range": _patched(self.resources, self.first_object + 20, "<i", 99),
        }
        for case, resources in cases.items():
            with self.subTest(case=case), self.assertRaises(ExtractionError):
                _read_language_asset(resources, self.scripts)

    def test_rejects_ambiguous_language_object(self) -> None:
        resources, _ = _asset(
            [(13, 114, self.raw), (91, 114, self.raw)],
            external_paths=("sharedassets0.assets", SCRIPT_FILE),
            script_ref=(2, SCRIPT_PATH_ID),
        )
        duplicate_path_id, _ = _resources(self.raw, other_path_id=13)
        for case, data in (("duplicate name", resources), ("duplicate path ID", duplicate_path_id)):
            with self.subTest(case=case), self.assertRaises(ExtractionError):
                _read_language_asset(data, self.scripts)

    def test_rejects_unbound_script_references(self) -> None:
        cases = {
            "unknown file ID": _resources(_behaviour(file_id=3))[0],
            "unknown path ID": _resources(_behaviour(path_id=404))[0],
            "unexpected external path": _resources(self.raw, external="other.assets")[0],
        }
        for case, resources in cases.items():
            with self.subTest(case=case), self.assertRaises(ExtractionError):
                _read_language_asset(resources, self.scripts)

    def test_rejects_different_script_asset_version(self) -> None:
        scripts = self.scripts.replace(UNITY_VERSION.encode(), b"2022.3.92f2")
        with self.assertRaisesRegex(ExtractionError, "versions differ"):
            _read_language_asset(self.resources, scripts)

    def test_rejects_wrong_script_type_or_identity(self) -> None:
        cases = {
            "class ID": (49, _script()),
            "class name": (115, _script(class_name="DifferentClass")),
            "namespace": (115, _script(namespace="Different.Namespace")),
            "assembly": (115, _script(assembly="Different.Assembly")),
        }
        for case, (class_id, payload) in cases.items():
            scripts, _ = _asset([(SCRIPT_PATH_ID, class_id, payload)])
            with self.subTest(case=case), self.assertRaises(ExtractionError):
                _read_language_asset(self.resources, scripts)
