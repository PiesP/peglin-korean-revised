"""An invalid game asset must fail before writing any outputs."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from peglin_l10n.cli import main


class ExtractionFailureTests(unittest.TestCase):
    def test_invalid_assets_preserves_outputs_for_game_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game_root = root / "game"
            asset = game_root / "Peglin_Data" / "resources.assets"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"fixture asset")
            asset.with_name("globalgamemanagers.assets").write_bytes(b"fixture")

            outputs = [root / name for name in ("snapshot", "overlay", "candidate")]
            for output in outputs:
                output.mkdir()
                (output / "previous.txt").write_text("preserve", encoding="utf-8")

            commands = (
                ["extract", "--output-dir", str(outputs[0])],
                [
                    "build-patch",
                    "--extracted-dir",
                    str(outputs[0]),
                    "--output-dir",
                    str(outputs[1]),
                ],
                [
                    "build-candidate",
                    "--extracted-dir",
                    str(outputs[0]),
                    "--output-dir",
                    str(outputs[1]),
                    "--candidate-dir",
                    str(outputs[2]),
                ],
            )
            for command in commands:
                with self.subTest(command=command[0]):
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        result = main([*command, "--game-root", str(game_root)])
                    self.assertEqual(2, result)
                    self.assertIn("Truncated Unity asset header", stderr.getvalue())
                    for output in outputs:
                        self.assertEqual(["previous.txt"], [p.name for p in output.iterdir()])
                        self.assertEqual(
                            "preserve", (output / "previous.txt").read_text(encoding="utf-8")
                        )
