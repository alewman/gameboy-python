# SPDX-License-Identifier: MIT
"""Mooneye's S-group tests on the SGB and SGB2 rows (2026-12-09).

Hardware-verified tier: the five acceptance ROMs whose names end in ``-S``, ``-sgb`` or ``-sgb2``
(boot_div-S, boot_div2-S, boot_hwio-S, boot_regs-sgb, boot_regs-sgb2), each run on the rows its
"Verified results" header names (SGB, SGB2). The pass criterion is Mooneye's (``LD B,B`` with the
Fibonacci registers).

From the real boot ROM (the player's SGB-CPU dump, found by ``boot.find_boot_rom`` through
``NO_INTRO_DIR``) every one passes on both rows. From skip-boot (``_skip_boot_sgb``) the hand-off
time is the commonest of the header-dependent ones, so the DIV-phase tests are not expected to
pass for every header: they are listed in SKIP_BOOT_FAILS, measured, and a pass there fails the
test so the list stays true.
"""

from pathlib import Path

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.boot import find_boot_rom
from gameboy_python.machines import MACHINES
from gameboy_python.testrom import run_mooneye
from tests.mooneye_meta import ROMS

#: test -> the rows its source's "Verified results" header names
TESTS = {
    "boot_div-S": ("sgb", "sgb2"),
    "boot_div2-S": ("sgb", "sgb2"),
    "boot_hwio-S": ("sgb", "sgb2"),
    "boot_regs-sgb": ("sgb",),
    "boot_regs-sgb2": ("sgb2",),
}
CASES = [(name, row) for name, rows in TESTS.items() for row in rows]
#: (test, row) that fail from skip-boot, measured 2026-12-09 (the hand-off time, see above)
#: boot_div-S's own header hands off 24 T after the commonest time (counter $D85C, OBSERVED)
SKIP_BOOT_FAILS: set[tuple[str, str]] = {
    ("boot_div-S", "sgb"),
    ("boot_div-S", "sgb2"),
    ("boot_div2-S", "sgb"),
    ("boot_div2-S", "sgb2"),
}

pytestmark = pytest.mark.skipif(ROMS is None, reason="run scripts/fetch_references.py")


def run(name: str, row: str, boot: bytes | None):
    rom = Path(ROMS / f"{name}.gb").read_bytes()
    return run_mooneye(GameBoy(load_cartridge(rom), MACHINES[row], boot_rom=boot), max_frames=1500)


@pytest.mark.parametrize(("name", "row"), CASES)
def test_from_skip_boot(name, row):
    result = run(name, row, None)
    if (name, row) in SKIP_BOOT_FAILS:
        assert not result.passed, "passes now: take it off SKIP_BOOT_FAILS"
    else:
        assert result.passed, f"{result.protocol}, registers {result.registers}"


@pytest.mark.parametrize(("name", "row"), CASES)
def test_from_the_real_boot_rom(name, row):
    boot, label = find_boot_rom(MACHINES[row].boot_rom)
    if boot is None:
        pytest.skip(f"no {MACHINES[row].boot_rom} boot ROM ({label})")
    result = run(name, row, boot)
    assert result.passed, f"{result.protocol}, registers {result.registers}"
