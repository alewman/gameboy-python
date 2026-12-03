# SPDX-License-Identifier: MIT
"""The Mega Duck row (megaduck-python's rungs 0-2 inside this board): the I/O decode and its data
permutations, power-on, MD1/MD2 and the SHA-1 table, and the 25 No-Intro images to their titles.

The register facts are megaduck-info's (CC0, ``555c6fe``): DOC. These tests prove the board does
what the documents say; they do not prove the documents right (megaduck-python U1, U4-U7).
"""

from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path

import pytest

from gameboy_python import MACHINES, GameBoy, MegaDuck, load_cartridge, load_megaduck_cartridge
from gameboy_python.cartridge.megaduck import DUCK_CARTS, MD1, MD2, Flat
from gameboy_python.megaduck import DUCK_TO_DMG, LCDC_DUCK_TO_DMG, nr32_volume, swap_nybbles

DUCK = MACHINES["megaduck"]


def flat_rom(program: bytes = b"\x18\xfe") -> bytes:
    """32 KB with ``program`` at $0000 (default ``jr -2``), not in DUCK_CARTS."""
    rom = bytearray(0x8000)
    rom[: len(program)] = program
    return bytes(rom)


def duck(program: bytes = b"\x18\xfe", **kwargs) -> MegaDuck:
    return MegaDuck(load_megaduck_cartridge(flat_rom(program), mapper="flat"), **kwargs)


# ----- the row ----------------------------------------------------------------------------------


def test_the_row_and_its_board_go_together():
    assert DUCK.boot_rom is None and DUCK.io_map == "megaduck" and not DUCK.certified
    cart = load_megaduck_cartridge(flat_rom(), mapper="flat")
    with pytest.raises(ValueError):
        GameBoy(cart, DUCK)  # the DMG decode would run a Duck game against the wrong registers
    with pytest.raises(ValueError):
        MegaDuck(cart, MACHINES["dmg"])


def test_power_on_is_zeros_at_0000():
    gb = duck()
    state = gb.cpu.capture_state()
    assert (state.pc, state.sp, state.a, state.f, state.b, state.c) == (0, 0, 0, 0, 0, 0)
    assert (state.d, state.e, state.h, state.l, state.ie, state.if_) == (0, 0, 0, 0, 0, 0)
    assert not gb.boot_mapped and not gb.ppu.lcd_on
    assert not any(gb.wram) and not any(gb.ppu.vram) and not any(gb.hram)
    gb.cpu.step()
    assert gb.cpu.pc == 0x0000  # jr -2 at the entry point


def test_seeded_power_on_is_repeatable():
    one, two, other = duck(seed=7), duck(seed=7), duck(seed=8)
    assert one.cpu.capture_state() == two.cpu.capture_state()
    assert one.wram == two.wram and one.ppu.vram == two.ppu.vram and any(one.wram)
    assert one.wram != other.wram
    assert one.cpu.pc == 0


# ----- the decode (rung 1) ----------------------------------------------------------------------

PICTURE = {  # Duck low byte -> the PPU attribute the DMG register behind it holds
    0x12: "scy",
    0x13: "scx",
    0x14: "obp0",
    0x15: "obp1",
    0x16: "wy",
    0x17: "wx",
    0x19: "lyc",
    0x1B: "bgp",
}


@pytest.mark.parametrize("low, name", sorted(PICTURE.items()))
def test_picture_registers_moved(low, name):
    gb = duck()
    gb._io_write(0xFF00 | low, 0x5A)
    assert getattr(gb.ppu, name) == 0x5A
    assert gb._io_read(0xFF00 | low) == 0x5A
    # the DMG address of the same register is something else on the Duck
    dmg = DUCK_TO_DMG[low]
    gb._io_write(0xFF00 | dmg, 0xA5)
    assert getattr(gb.ppu, name) == 0x5A


def test_ly_stat_and_dma_moved():
    gb = duck()
    gb.ppu.write_lcdc(0x80)
    gb.run_frames(1)
    assert gb._io_read(0xFF18) == gb.ppu.read_ly()
    assert gb._io_read(0xFF11) == gb.ppu.read_stat()
    gb._io_write(0xFF1A, 0xC0)
    assert gb.dma.register == 0xC0


@pytest.mark.parametrize("duck_bit", range(8))
def test_lcdc_each_bit_alone(duck_bit):
    gb = duck()
    gb._io_write(0xFF10, 1 << duck_bit)
    assert gb.ppu.lcdc == 1 << LCDC_DUCK_TO_DMG[duck_bit]
    assert gb._io_read(0xFF10) == 1 << duck_bit


def test_lcdc_bit_meanings():
    """MDI's table by name: Duck bit 6 is BG enable, 3 the window map, 2 the BG map, 1 OBJ size,
    0 OBJ enable; 7, 5, 4 are the DMG's."""
    assert LCDC_DUCK_TO_DMG == (1, 2, 3, 6, 4, 5, 0, 7)


SOUND = {  # Duck low byte -> DMG low byte, the registers whose data pass unchanged
    0x20: 0x10,
    0x22: 0x11,
    0x23: 0x13,
    0x24: 0x14,
    0x25: 0x16,
    0x28: 0x18,
    0x29: 0x19,
    0x2A: 0x1A,
    0x2B: 0x1B,
    0x2D: 0x1E,
    0x2E: 0x1D,
    0x40: 0x20,
    0x43: 0x23,
    0x44: 0x24,
    0x45: 0x26,
    0x46: 0x25,
}


def test_the_sound_map_is_mdis():
    for low, dmg in SOUND.items():
        assert DUCK_TO_DMG[low] == dmg
    assert DUCK_TO_DMG[0x21] == 0x12 and DUCK_TO_DMG[0x27] == 0x17
    assert DUCK_TO_DMG[0x42] == 0x21 and DUCK_TO_DMG[0x41] == 0x22 and DUCK_TO_DMG[0x2C] == 0x1C


def _powered(gb: MegaDuck) -> MegaDuck:
    gb._io_write(0xFF45, 0x80)  # NR52 at the Duck's address: the APU on
    return gb


def test_nr52_and_nr50_moved():
    gb = _powered(duck())
    assert gb.apu.read(0xFF26) & 0x80
    gb._io_write(0xFF44, 0x77)
    assert gb.apu.read(0xFF24) == 0x77 and gb._io_read(0xFF44) == 0x77
    gb._io_write(0xFF46, 0x3C)
    assert gb.apu.read(0xFF25) == 0x3C and gb._io_read(0xFF46) == 0x3C


@pytest.mark.parametrize("low, dmg", [(0x21, 0x12), (0x27, 0x17), (0x42, 0x21), (0x41, 0x22)])
def test_envelope_and_noise_nybbles_swapped(low, dmg):
    gb = _powered(duck())
    gb._io_write(0xFF00 | low, 0xF3)
    assert gb.apu.read(0xFF00 | dmg) == 0x3F  # the DMG register sees the nybbles swapped
    assert gb._io_read(0xFF00 | low) == 0xF3  # and the Duck's CPU reads its own order back


@pytest.mark.parametrize("duck_code, dmg_code", [(0, 0), (1, 3), (2, 2), (3, 1)])
def test_nr32_volume_code(duck_code, dmg_code):
    gb = _powered(duck())
    gb._io_write(0xFF2C, duck_code << 5)
    assert (gb.apu.read(0xFF1C) >> 5) & 3 == dmg_code
    assert (gb._io_read(0xFF2C) >> 5) & 3 == duck_code


def test_conversions_are_involutions():
    for value in range(256):
        assert swap_nybbles(swap_nybbles(value)) == value
        assert nr32_volume(nr32_volume(value)) == value


def test_unchanged_registers():
    gb = duck()
    gb._io_write(0xFF06, 0x42)
    assert gb.timer.tma == 0x42 and gb._io_read(0xFF06) == 0x42
    gb._io_write(0xFF01, 0x99)
    assert gb.serial.sb == 0x99
    gb._io_write(0xFF0F, 0x04)
    assert gb.cpu.if_ & 0x1F == 0x04
    gb._io_write(0xFF30, 0x12)
    assert gb.apu.read(0xFF30) == 0x12  # wave RAM, the channel off


HOLES = [0x03, *range(0x08, 0x0F), *range(0x1C, 0x20), 0x26, 0x2F, 0x47, 0x50, 0x60, 0x7F]


@pytest.mark.parametrize("low", HOLES)
def test_holes_read_ff(low):
    gb = duck()
    gb._io_write(0xFF00 | low, 0x00)
    assert gb._io_read(0xFF00 | low) == 0xFF


def test_dmg_rows_keep_the_dmg_decode():
    gb = GameBoy(load_cartridge(bytes(0x8000)), MACHINES["dmg"])
    gb._io_write(0xFF42, 0x5A)
    assert gb.ppu.scy == 0x5A and gb._io_read(0xFF42) == 0x5A
    gb._io_write(0xFF40, 0x01)
    assert gb.ppu.lcdc == 0x01


# ----- cartridges (rung 2) ----------------------------------------------------------------------


def test_unknown_image_needs_a_mapper():
    with pytest.raises(ValueError, match="mapper="):
        load_megaduck_cartridge(flat_rom())
    with pytest.raises(ValueError):
        load_megaduck_cartridge(flat_rom(), mapper="mbc1")
    cart = load_megaduck_cartridge(flat_rom(), mapper="flat")
    assert isinstance(cart, Flat) and cart.header.ram_bytes == 0


def test_table_covers_the_census():
    kinds = [mapper for mapper, _name in DUCK_CARTS.values()]
    assert len(DUCK_CARTS) == 25
    assert (kinds.count("flat"), kinds.count("md1"), kinds.count("md2")) == (9, 2, 14)


def banked(size: int) -> bytes:
    """Every 16 KB bank filled with its number."""
    return b"".join(bytes([n]) * 0x4000 for n in range(size // 0x4000))


def test_md1_swaps_32k_at_b000():
    cart = load_megaduck_cartridge(banked(0x10000), mapper="md1")
    assert isinstance(cart, MD1)
    assert (cart.read(0x0000, 0), cart.read(0x7FFF, 0)) == (0, 1)
    cart.write(0xB000, 1, 0)
    assert (cart.read(0x0000, 0), cart.read(0x7FFF, 0)) == (2, 3)
    cart.write(0x0001, 0, 0)  # MD2's register: nothing on an MD1
    assert cart.read(0x0000, 0) == 2
    cart.write(0xB000, 0xFE, 0)  # D0 only
    assert cart.read(0x0000, 0) == 0
    assert cart.read(0xA000, 0) is None  # no RAM


def test_md2_banks_16k_at_0001():
    cart = load_megaduck_cartridge(banked(0x20000), mapper="md2")
    assert isinstance(cart, MD2)
    assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0, 1)  # power-on: bank 1
    cart.write(0x0001, 7, 0)
    assert (cart.read(0x3FFF, 0), cart.read(0x4000, 0)) == (0, 7)
    cart.write(0x0001, 0, 0)
    assert cart.read(0x4000, 0) == 1  # 0 selects 1 (HYPOTHESIS U9)
    cart.write(0xB000, 1, 0)  # MD1's register: nothing on an MD2
    assert cart.read(0x4000, 0) == 1


def test_the_board_reaches_the_md2_latch():
    """``ld a,3; ld ($0001),a; ld a,($4000); ld ($C000),a; jr -2`` on a 128 KB MD2."""
    rom = bytearray(banked(0x20000))
    rom[:13] = bytes.fromhex("3E03 EA0100 FA0040 EA00C0 18FE".replace(" ", ""))
    gb = MegaDuck(load_megaduck_cartridge(bytes(rom), mapper="md2"))
    for _ in range(8):
        gb.cpu.step()
    assert gb.wram[0] == 3


# ----- the 25 No-Intro images (rungs 0 and 2) ---------------------------------------------------

DUCK_DIR = Path(os.environ.get("NO_INTRO_DIR", "No-Intro")) / "Welback - Mega Duck"
ZIPS = sorted(DUCK_DIR.glob("*.zip")) if DUCK_DIR.exists() else []
#: frames to the title: every image shows it by frame 900 on this board (2026-12-02; Commin 5 in 1
#: its menu), except two that play an intro first and show the title once START is pressed
TITLE_FRAMES = 900
#: the two with an intro: START held for 10 frames from frame 600
START_AT = {"Ant Soldiers (World)": 600, "Beast Fighter (World)": 600}


def _read(path: Path) -> bytes:
    with zipfile.ZipFile(path) as archive:
        return archive.read(archive.infolist()[0])


@pytest.mark.slow
@pytest.mark.skipif(not ZIPS, reason="set NO_INTRO_DIR to a No-Intro set with Welback - Mega Duck")
@pytest.mark.parametrize("path", ZIPS, ids=[p.stem for p in ZIPS])
def test_no_intro_image_boots_to_its_title(path):
    """Each image is in the table, gets its mapper from it, and by TITLE_FRAMES has the LCD on and
    a picture of at least two shades. That the picture is the title was looked at, all 25, on
    2026-12-02 (docs/megaduck.md); the assertion itself only catches a blank or dead board."""
    rom = _read(path)
    assert hashlib.sha1(rom).hexdigest() in DUCK_CARTS
    gb = MegaDuck(load_megaduck_cartridge(rom))
    start = START_AT.get(path.stem)
    if start is None:
        gb.run_frames(TITLE_FRAMES)
    else:
        gb.run_frames(start)
        gb.joypad.set_pressed("start", True)
        gb.run_frames(10)
        gb.joypad.set_pressed("start", False)
        gb.run_frames(TITLE_FRAMES - start - 10)
    frame = gb.ppu.frame
    assert gb.ppu.lcd_on
    assert len(set(frame)) >= 2 and sum(1 for v in frame if v) >= 200


@pytest.mark.skipif(not ZIPS, reason="set NO_INTRO_DIR to a No-Intro set with Welback - Mega Duck")
def test_the_frontend_finds_the_row_by_sha1():
    from gameboy_python.frontend import machine_for

    assert {machine_for(_read(path)) for path in ZIPS} == {"megaduck"}


def test_no_object_outgrows_pypy_layout():
    from tests.test_pypy_layout import LIMIT, objects

    gb = duck()
    gb.run_frames(2)
    big = [(n, len(vars(o))) for n, o in objects(gb) if hasattr(o, "__dict__")]
    assert [b for b in big if b[1] >= LIMIT] == []
