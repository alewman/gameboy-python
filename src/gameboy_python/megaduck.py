# SPDX-License-Identifier: MIT
"""The Mega Duck: the DMG board behind the Duck's I/O wiring, with no boot ROM.

Every known difference between a Mega Duck and a DMG is wiring (megaduck-python ``4a1cb7c``,
docs/relation-to-gameboy.md and registers.md): the picture and sound registers sit at other
addresses, six registers have their data lines in another order, the cartridge has its own bank
latches (``cartridge/megaduck.py``) and there is no boot ROM. So the Duck is this board's DMG
behaviour seen through a decode table, and nothing in the DMG path changes: ``MegaDuck`` translates
an I/O address and its data, then hands them to the DMG's own ``_io_read`` / ``_io_write``.

That the Duck's SoC behaves as a DMG-CPU B once its wiring is undone is a HYPOTHESIS
(megaduck-python U1): no test ROM has been run on a unit. It rests on megaduck-info's porting
notes, which treat the Duck so and whose homebrew runs on units, and on MAME driving unchanged DMG
devices behind such a map (OBSERVED: its device list, not its source).

Sources: megaduck-info (bbbbbr, CC0-1.0, git ``555c6fe``; "MDI"), sections "Graphics Register
Address Changes", "Graphics Register Bit Flag Changes", "Sound Register Changes Table", "Sound
Register Value/Data Changes", "Porting from Game Boy to Mega Duck"; checked line by line against
bbbbbr's Mega Duck ``hardware.inc`` by megaduck-python (2026-11-26). DOC throughout. MAME's Game
Boy and Mega Duck source files were not read (megaduck-python decision 6).

Provisional: megaduck-python's handoff-brief decisions 1, 3 and 4, taken 2026-12-02 as defaults.
"""

from __future__ import annotations

import random

from sm83_python import CPUState

from gameboy_python.board import GameBoy
from gameboy_python.cartridge import Cartridge
from gameboy_python.machines import MEGADUCK, Machine

# ----- the I/O decode ------------------------------------------------------------------------

#: Duck I/O address (low byte) -> the DMG register it reaches (low byte). DOC: MDI's three tables.
#: Unchanged (MDI "Serial Link Port"; hardware.inc's unconditional constants): P1, SB, SC,
#: DIV/TIMA/TMA/TAC, IF and wave RAM. No $FF50: there is no boot ROM.
DUCK_TO_DMG: dict[int, int] = {
    0x00: 0x00,  # P1
    0x01: 0x01,  # SB
    0x02: 0x02,  # SC
    0x04: 0x04,  # DIV
    0x05: 0x05,  # TIMA
    0x06: 0x06,  # TMA
    0x07: 0x07,  # TAC
    0x0F: 0x0F,  # IF
    # picture (MDI "Graphics Register Address Changes")
    0x10: 0x40,  # LCDC (data lines moved: LCDC_DUCK_TO_DMG)
    0x11: 0x41,  # STAT (bits not listed as changed: HYPOTHESIS, megaduck-python U4)
    0x12: 0x42,  # SCY
    0x13: 0x43,  # SCX
    0x14: 0x48,  # OBP0
    0x15: 0x49,  # OBP1
    0x16: 0x4A,  # WY
    0x17: 0x4B,  # WX
    0x18: 0x44,  # LY
    0x19: 0x45,  # LYC
    0x1A: 0x46,  # DMA
    0x1B: 0x47,  # BGP
    # sound (MDI "Sound Register Changes Table")
    0x20: 0x10,  # NR10
    0x21: 0x12,  # NR12 (nybbles swapped)
    0x22: 0x11,  # NR11
    0x23: 0x13,  # NR13
    0x24: 0x14,  # NR14
    0x25: 0x16,  # NR21
    0x27: 0x17,  # NR22 (nybbles swapped)
    0x28: 0x18,  # NR23
    0x29: 0x19,  # NR24
    0x2A: 0x1A,  # NR30
    0x2B: 0x1B,  # NR31
    0x2C: 0x1C,  # NR32 (volume code: NR32_SWAP)
    0x2D: 0x1E,  # NR34
    0x2E: 0x1D,  # NR33
    **{low: low for low in range(0x30, 0x40)},  # wave RAM
    0x40: 0x20,  # NR41
    0x41: 0x22,  # NR43 (nybbles swapped)
    0x42: 0x21,  # NR42 (nybbles swapped)
    0x43: 0x23,  # NR44
    0x44: 0x24,  # NR50
    0x45: 0x26,  # NR52
    0x46: 0x25,  # NR51
}
#: Duck addresses no source describes ($FF03, $FF08-$FF0E, $FF1C-$FF1F, $FF26, $FF2F, $FF47-$FF7F)
#: read $FF and ignore writes, as the DMG's unmapped registers do: HYPOTHESIS (megaduck-python U6;
#: the register read-back probe in PROBE-QUEUE.md would settle it).
UNMAPPED_READ = 0xFF

#: LCDC, Duck bit -> DMG bit (MDI "Graphics Register Bit Flag Changes"): 7, 5 and 4 stay; the
#: Duck's bit 6 is BG enable (DMG 0), 3 the window map (DMG 6), 2 the BG map (DMG 3), 1 OBJ size
#: (DMG 2), 0 OBJ enable (DMG 1).
LCDC_DUCK_TO_DMG = (1, 2, 3, 6, 4, 5, 0, 7)  # index: Duck bit
#: the Duck's LCDC low byte
DUCK_LCDC = 0x10
#: the nybble-swapped sound registers, by Duck low byte: NR12, NR22, NR42, NR43 (MDI "Sound
#: Register Value/Data Changes" 1: "the value to write (or the value read)")
NYBBLE_SWAPPED = (0x21, 0x27, 0x42, 0x41)
#: NR32's Duck low byte; its volume code (bits 6-5) is negated mod 4: Duck 01 = 25 % and 11 = 100 %,
#: DMG 01 = 100 % and 11 = 25 % (MDI "Sound Register Value/Data Changes" 2)
DUCK_NR32 = 0x2C

# Reads come back through the same wiring, inverted: MDI says the conversions apply to "the value
# to write (or the value read)". That reads are permuted too is MDI's statement, not a measurement
# (HYPOTHESIS, megaduck-python U5).


def _lcdc_tables() -> tuple[bytes, bytes]:
    to_dmg = bytearray(256)
    to_duck = bytearray(256)
    for value in range(256):
        dmg = 0
        for duck_bit, dmg_bit in enumerate(LCDC_DUCK_TO_DMG):
            if value >> duck_bit & 1:
                dmg |= 1 << dmg_bit
        to_dmg[value] = dmg
        to_duck[dmg] = value
    return bytes(to_dmg), bytes(to_duck)


#: LCDC written by the Duck's CPU -> the PPU's (DMG) LCDC, and the inverse for reads
LCDC_TO_DMG, LCDC_TO_DUCK = _lcdc_tables()


def swap_nybbles(value: int) -> int:
    """MDI's ``(value << 4) | (value >> 4)`` on a byte; its own inverse."""
    return ((value << 4) | (value >> 4)) & 0xFF


def nr32_volume(value: int) -> int:
    """MDI's ``(~value + 0x20) & 0x60`` on bits 6-5 (00, 01, 10, 11 -> 00, 11, 10, 01: its own
    inverse); the other bits pass unchanged."""
    return (value & ~0x60 & 0xFF) | ((~value + 0x20) & 0x60)


def to_dmg(low: int, value: int) -> int:
    """A byte the Duck's CPU writes to I/O ``low``, as the DMG register behind it receives it."""
    if low == DUCK_LCDC:
        return LCDC_TO_DMG[value]
    if low in NYBBLE_SWAPPED:
        return swap_nybbles(value)
    if low == DUCK_NR32:
        return nr32_volume(value)
    return value


def to_duck(low: int, value: int) -> int:
    """A byte the DMG register behind Duck I/O ``low`` returns, as the Duck's CPU reads it."""
    if low == DUCK_LCDC:
        return LCDC_TO_DUCK[value]
    if low in NYBBLE_SWAPPED:
        return swap_nybbles(value)
    if low == DUCK_NR32:
        return nr32_volume(value)
    return value


# ----- the board -----------------------------------------------------------------------------


class MegaDuck(GameBoy):
    """A Mega Duck handheld: a Duck cartridge (``load_megaduck_cartridge``), no boot ROM.

    ``seed``: None (the default) powers on with zeros in the CPU's registers and in WRAM, VRAM, OAM
    and HRAM; an integer fills them from that seed instead. MDI ("Porting": "Initial registers",
    "VRAM data") says the registers are "random at startup ... with some affinity toward 0xFFFF /
    0x0000" and VRAM holds "(consistent) random data" (OBSERVED by its contributors; nothing
    measured). Both fills are HYPOTHESIS (megaduck-python U7); zeros keep traces and gates
    deterministic (decision 4). The seeded fill is uniform, not the affinity MDI describes.
    """

    io_map = "megaduck"

    def __init__(
        self, cartridge: Cartridge, machine: Machine = MEGADUCK, seed: int | None = None
    ) -> None:
        self.seed = seed
        super().__init__(cartridge, machine, boot_rom=None)

    # ----- power-on ---------------------------------------------------------------------------

    def _skip_boot(self) -> None:
        """Power-on: there is no boot ROM and so no hand-off state to fit (MDI "System ROMs":
        "Handheld Model: No System/Boot ROM"). The CPU starts at $0000 in the cartridge (MDI:
        "Program Entry Point: 0x0000"; census: all 25 images start with a jump there), and every
        unit is in this board's power-on state, the one the DMG boot ROM starts from (HYPOTHESIS:
        U1; the DMG's own power-on PPU, APU and counter phase are this board's choices for the
        DMG). SP is 0, as MAME starts it (OBSERVED: its first trace line, megaduck-python
        mame-oracle.md)."""
        if self.seed is None:
            self.cpu.restore_state(CPUState(pc=0x0000))
            return
        rng = random.Random(self.seed)
        regs = {name: rng.randrange(256) for name in ("a", "b", "c", "d", "e", "h", "l")}
        f = rng.randrange(16) << 4
        self.cpu.restore_state(CPUState(**regs, f=f, sp=rng.randrange(0x10000), pc=0x0000))
        for memory in (self.wram, self.ppu.vram, self.ppu.oam, self.hram):
            memory[:] = rng.randbytes(len(memory))

    # ----- I/O ---------------------------------------------------------------------------------

    def _io_read(self, address: int) -> int:
        low = address & 0xFF
        dmg = DUCK_TO_DMG.get(low)
        if dmg is None:
            return UNMAPPED_READ
        return to_duck(low, super()._io_read(0xFF00 | dmg))

    def _io_write(self, address: int, value: int) -> None:
        low = address & 0xFF
        dmg = DUCK_TO_DMG.get(low)
        if dmg is not None:
            super()._io_write(0xFF00 | dmg, to_dmg(low, value))


__all__ = [
    "DUCK_TO_DMG",
    "LCDC_DUCK_TO_DMG",
    "LCDC_TO_DMG",
    "LCDC_TO_DUCK",
    "MegaDuck",
    "nr32_volume",
    "swap_nybbles",
    "to_dmg",
    "to_duck",
]
