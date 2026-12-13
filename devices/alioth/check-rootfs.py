"""Check Alioth hardware requirements in the assembled root filesystem."""

import argparse
import configparser
import sys
from pathlib import Path


def check_iwd(path: Path) -> None:
    config = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    config.optionxform = str
    config.read_string(path.read_text(encoding="utf-8"), source=str(path))
    if config.get("DriverQuirks", "DefaultInterface", fallback=None) != "ath11k_pci":
        raise ValueError(f"{path}: set DefaultInterface=ath11k_pci in [DriverQuirks] to preserve wlan0")


def check_sqe(path: Path) -> None:
    # adreno_fw_create_bo() skips the first word. A650 checks the next word's low 12 bits.
    with path.open("rb") as firmware:
        header = firmware.read(8)
    if len(header) != 8:
        raise ValueError(f"{path}: incomplete A650 SQE header")
    version = int.from_bytes(header[4:], "little") & 0xFFF
    if version < 0x095:
        raise ValueError(
            f"{path}: A650 SQE 0x{version:03x} is older than 0x095, use linux-firmware/qcom/a650_sqe.fw"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check-firmware", action="store_true")
    args = parser.parse_args()
    try:
        check_iwd(args.root / "etc/iwd/main.conf")
        if args.check_firmware:
            check_sqe(args.root / "usr/lib/firmware/qcom/a650_sqe.fw")
    except (OSError, ValueError, configparser.Error) as error:
        sys.exit(str(error))
