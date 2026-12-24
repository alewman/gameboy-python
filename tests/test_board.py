# SPDX-License-Identifier: MIT
"""The board run as a host runs it, and the Color's VRAM DMA, on programs made here."""

from __future__ import annotations

import pytest

from gameboy_python import MACHINES, GameBoy, load_cartridge

FRAME = 70224


def board(program: bytes, machine: str = "cgb") -> GameBoy:
    """``program`` at $0100; every 16-byte block of the second ROM bank holds its own number."""
    rom = bytearray(0x8000)
    rom[0x100 : 0x100 + len(program)] = program
    rom[0x143] = 0x80
    for i in range(0x4000, 0x8000):
        rom[i] = (i >> 4 & 0x3F) + 0x40
    return GameBoy(load_cartridge(bytes(rom)), MACHINES[machine])


def ldh(register: int, value: int) -> bytes:
    return bytes((0x3E, value, 0xE0, register))  # LD A,value; LDH (register),A


def keep(register: int, at: int) -> bytes:
    return bytes((0xF0, register, 0xE0, at))  # LDH A,(register); LDH (at),A


def line(ly: int) -> bytes:
    return bytes((0xF0, 0x44, 0xFE, ly, 0x20, 0xFA))  # wait for LY


END = b"\x18\xfe"


# -- run_frames ----------------------------------------------------------------------


@pytest.mark.parametrize("machine", ["dmg-b", "cgb"])
@pytest.mark.parametrize(
    "end", [END, b"\xf3\x76", b"\x10\x00", b"\xd3"], ids=["loop", "halt", "stop", "locked"]
)
def test_a_frame_with_the_lcd_off_is_a_frame_of_time(machine, end):
    gb = board(line(144) + ldh(0x40, 0x00) + end, machine)
    gb.run_frames(2)
    pictures = gb.ppu.frames
    assert not gb.ppu.lcd_on
    for count in (1, 3):
        start = gb.t
        gb.run_frames(count)
        assert count * FRAME <= gb.t - start < count * (FRAME + 32)
    assert gb.ppu.frames == pictures


def test_a_frame_with_the_lcd_on_ends_at_its_vblank():
    gb = board(END)
    gb.run_frames(1)
    for count in (1, 1, 5):
        frames, start = gb.ppu.frames, gb.t
        gb.run_frames(count)
        assert gb.ppu.frames == frames + count and gb.ppu.read_ly() in (0x90, 0x8F)
        assert abs(gb.t - start - count * FRAME) < 32
    vblank = gb.t
    while gb.t < vblank + 30000:
        gb.step()
    gb.run_frames(1)  # from the middle of a picture: to its VBlank, not a whole frame on
    assert abs(gb.t - vblank - FRAME) < 32


# -- VRAM DMA ------------------------------------------------------------------------


def to_vram(destination: int, control: int) -> bytes:
    return (
        ldh(0x51, 0x40) + ldh(0x52, 0) + ldh(0x53, destination >> 8) + ldh(0x54, destination & 0xFF)
        + ldh(0x55, control)
    )  # fmt: skip


def blocks(gb: GameBoy, *addresses: int) -> list[int]:
    """The number of the ROM block that landed at each address, 0 for none."""
    return [max(0, gb.ppu.vram[a - 0x8000] - 0x3F) for a in addresses]


def after(program: bytes) -> GameBoy:
    gb = board(program + END)
    gb.ppu.vram[:] = bytes(len(gb.ppu.vram))
    while gb.t < 3 * FRAME:
        gb.cpu.step()
    return gb


OFF = line(144) + ldh(0x40, 0x00)
SEAM = (0x9FE0, 0x9FF0, 0x8000, 0x8010, 0x8020)


@pytest.mark.parametrize("destination", [0x9FE0, 0xDFE0, 0x7FE0, 0x1FE0])
def test_a_destination_past_9fff_goes_on_at_8000(destination):
    """Gambatte's dma_dst_wrap_1 on the Color it was captured on ($DFF0). The other destinations
    are inferred from the 16-bit counter: no hardware verdict here has them."""
    gb = after(OFF + to_vram(destination, 3) + keep(0x55, 0x80))
    assert blocks(gb, *SEAM) == [1, 2, 3, 4, 0]
    assert gb.hram[0] == 0xFF


def test_a_destination_past_ffff_ends_the_transfer():
    """Gambatte's dma_dst_wrap_2 ($FFF0). What $FF55 then reads is OBSERVED on SameBoy only."""
    gb = after(OFF + to_vram(0xFFE0, 5) + keep(0x55, 0x80))
    assert blocks(gb, *SEAM) == [1, 2, 0, 0, 0]
    assert gb.hram[0] == 0x83
    gb = after(OFF + to_vram(0xFFE0, 5) + ldh(0x55, 0) + keep(0x55, 0x80))
    assert blocks(gb, *SEAM) == [1, 2, 3, 0, 0]  # a new one goes on at $8000
    assert gb.hram[0] == 0xFF
    gb = after(OFF + to_vram(0xFFE0, 1) + keep(0x55, 0x80))
    assert blocks(gb, *SEAM) == [1, 2, 0, 0, 0]  # it just fits
    assert gb.hram[0] == 0xFF


def test_a_destination_past_ffff_ends_an_hblank_transfer():
    program = line(145) + to_vram(0xFFE0, 0x84) + line(1) + keep(0x55, 0x80)
    gb = after(program + line(10) + keep(0x55, 0x81))
    assert blocks(gb, *SEAM) == [1, 2, 0, 0, 0]
    assert (gb.hram[0], gb.hram[1]) == (0x03, 0x82)
    assert not gb.hdma_hblank


@pytest.mark.parametrize("value", [0x00, 0x05, 0x7F])
def test_ff55_after_a_stop_reads_the_length_written(value):
    """OBSERVED on SameBoy; Pan Docs says the blocks that remained (undocumented-behavior.md)."""
    program = line(145) + to_vram(0x8000, 0x8F) + line(5) + keep(0x55, 0x80)
    gb = after(program + ldh(0x55, value) + keep(0x55, 0x81))
    assert (gb.hram[0], gb.hram[1]) == (0x0A, 0x80 | value)
