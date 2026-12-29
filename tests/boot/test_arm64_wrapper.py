import runpy
import struct
import unittest
from io import BytesIO
from pathlib import Path

wrap = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/boot/wrap-arm64-image"))["wrap"]


class Arm64WrapperTest(unittest.TestCase):
    @staticmethod
    def image(size: int = 0x1200000, text: int = 0, pe: int = 0, flags: int = 10) -> bytes:
        return struct.pack("<8xQQQ24x4sI", text, size, flags, b"ARM\x64", pe) + b"Linux"

    def test_reject_big_endian_image(self) -> None:
        with self.assertRaisesRegex(ValueError, "little-endian"):
            wrap(BytesIO(self.image(flags=11)), 0x80000, 0x1f80000)

    def test_check_only_reads_header(self) -> None:
        stream = BytesIO(self.image())
        wrap(stream, 0x80000, 0x1f80000)
        self.assertEqual(stream.tell(), 64)

    def test_legacy_entry(self) -> None:
        image = self.image()
        output = BytesIO()
        wrap(BytesIO(image), 0x80000, 0x1f80000, output)
        wrapped = output.getvalue()
        branch, offset, footprint, flags = struct.unpack_from("<I4xQQQ", wrapped)
        self.assertEqual(branch >> 26, 0b000101)
        target = (branch & 0x03ffffff) << 2
        self.assertEqual(0xa0080000 + target, 0xa0200000)
        self.assertEqual(wrapped[target:], image)
        self.assertEqual(wrapped[56:60], b"ARM\x64")
        self.assertEqual((offset, footprint, flags), (0x80000, 0x1380000, 10))

    def test_reject_invalid_or_overlapping_image(self) -> None:
        wrap(BytesIO(self.image(size=30 << 20)), 0x80000, 0x1f80000)
        for image in (b"", bytes(64), self.image(0), self.image(64), self.image((30 << 20) + 1),
                      self.image(text=0x80000), self.image(pe=64)):
            with self.subTest(image=image), self.assertRaises(ValueError):
                wrap(BytesIO(image), 0x80000, 0x1f80000)
