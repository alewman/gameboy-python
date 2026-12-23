# SPDX-License-Identifier: MIT
"""Cartridge boards: Mooneye emulator-only (MBC1, MBC1M, MBC2, MBC5), the MBC3 clock, MMM01."""

from __future__ import annotations

from pathlib import Path

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.cartridge import MBC1, MBC3, MMM01
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO
from gameboy_python.machines import CLOCK_HZ
from gameboy_python.testrom import run_mooneye
from tests.pngread import read_shades

GBTR = Path(__file__).parent / "test_roms" / "gbtr"
EMULATOR_ONLY = sorted((GBTR / "mooneye-test-suite" / "emulator-only").rglob("*.gb"))
RTC3 = GBTR / "rtc3test"


@pytest.mark.skipif(not EMULATOR_ONLY, reason="run scripts/fetch_references.py")
@pytest.mark.parametrize(
    "path", EMULATOR_ONLY, ids=[f"{p.parent.name}/{p.stem}" for p in EMULATOR_ONLY]
)
def test_mooneye_emulator_only(path):
    result = run_mooneye(GameBoy(load_cartridge(path.read_bytes())), max_frames=600)
    assert result.passed, result.registers


def test_multicart_is_found_by_its_second_logo():
    path = GBTR / "mooneye-test-suite" / "emulator-only" / "mbc1" / "multicart_rom_8Mb.gb"
    if not path.exists():
        pytest.skip("run scripts/fetch_references.py")
    cart = load_cartridge(path.read_bytes())
    assert isinstance(cart, MBC1) and cart.multicart


@pytest.mark.skipif(not (RTC3 / "rtc3test.gb").exists(), reason="run scripts/fetch_references.py")
@pytest.mark.parametrize("index, name", [(0, "basic-tests"), (1, "range-tests")])
def test_rtc3test_pictures(index, name):
    """rtc3test (a detector: docs/cartridge.md) with the clock tied to emulated time."""
    box: list[GameBoy] = []
    cart = load_cartridge(
        (RTC3 / "rtc3test.gb").read_bytes(), clock=lambda: (box[0].t if box else 0) / CLOCK_HZ
    )
    gb = GameBoy(cart)
    box.append(gb)
    gb.run_frames(30)
    for button in ["down"] * index + ["a"]:
        gb.joypad.set_pressed(button, True)
        gb.run_frames(3)
        gb.joypad.set_pressed(button, False)
        gb.run_frames(5)
    gb.run_frames(60 * (40 + 20 * index))
    want, _w, _h = read_shades(RTC3 / f"rtc3test-{name}-dmg.png")
    assert gb.ppu.frame == want


def mbc3(clock):
    rom = bytearray(0x8000)
    rom[0x147], rom[0x148], rom[0x149] = 0x10, 0, 3  # MBC3+TIMER+RAM+BATTERY
    return load_cartridge(bytes(rom), clock=clock)


def read_clock(cart, register, now):
    cart.write(0x6000, 0, 0)
    cart.write(0x6000, 1, 0)
    cart.write(0x4000, register, 0)
    return cart.read(0xA000, 0)


def test_mbc3_clock_counts_latches_and_halts():
    now = [100.0]
    cart = mbc3(lambda: now[0])
    assert isinstance(cart, MBC3)
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 0x08, 0)
    cart.write(0xA000, 58, 0)  # seconds = 58 (restarts the sub-second count)
    now[0] += 3
    assert read_clock(cart, 0x08, now) == 1 and read_clock(cart, 0x09, now) == 1
    cart.write(0x4000, 0x0C, 0)
    cart.write(0xA000, 0x40, 0)  # halt
    now[0] += 500
    assert read_clock(cart, 0x08, now) == 1  # frozen
    cart.write(0x4000, 0x0C, 0)
    cart.write(0xA000, 0x00, 0)  # run again
    now[0] += 60
    assert read_clock(cart, 0x09, now) == 2


def test_mbc3_select_is_four_bits_with_holes():
    """CasualPokePlayer's rtc-invalid-banks-test, as the Emulator Shootout expects it."""
    cart = mbc3(lambda: 0.0)
    cart.write(0x0000, 0x0A, 0)
    for bank in range(4):
        cart.write(0x4000, bank, 0)
        cart.write(0xA000, bank, 0)
    for register in range(0x08, 0x0D):
        cart.write(0x4000, register, 0)
        cart.write(0xA000, register, 0)
    cart.write(0x6000, 0, 0)
    row = [0, 1, 2, 3, 0xFF, 0xFF, 0xFF, 0xFF, 8, 9, 10, 11, 0, 0xFF, 0xFF, 0xFF]  # $0C & $C1
    for high in range(0, 0x100, 0x10):
        got = []
        for select in range(16):
            cart.write(0x4000, high | select, 0)
            got.append(cart.read(0xA000, 0))
        assert got == row
    cart.write(0x4000, 0x05, 0)
    cart.write(0xA000, 0x77, 0)  # a hole takes no write
    assert [cart.ram[b << 13] for b in range(4)] == [0, 1, 2, 3]


def test_mbc3_latches_on_any_write():
    """CasualPokePlayer's latch-rtc-test: one write to $6000-$7FFF latches, whatever its value."""
    cart = mbc3(lambda: 0.0)
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 0x09, 0)
    cart.write(0xA000, 0x2A, 0)
    assert cart.read(0xA000, 0) == 0  # not latched yet
    cart.write(0x7FFF, 0x55, 0)
    assert cart.read(0xA000, 0) == 0x2A


def test_mbc3_day_counter_overflow_is_sticky():
    now = [0.0]
    cart = mbc3(lambda: now[0])
    cart.write(0x0000, 0x0A, 0)
    for register, value in ((0x0A, 23), (0x09, 59), (0x08, 59), (0x0B, 255), (0x0C, 1)):
        cart.write(0x4000, register, 0)
        cart.write(0xA000, value, 0)
    now[0] += 1
    assert read_clock(cart, 0x0C, now) & 0x80  # 511 days + 1 s: carry
    now[0] += 86400 * 3
    assert read_clock(cart, 0x0C, now) & 0x80  # still set


def test_mbc3_save_has_the_48_byte_trailer():
    cart = mbc3(lambda: 5.0)
    data = cart.save_ram()
    assert data is not None and len(data) == 0x8000 + 48


@pytest.mark.parametrize("register, first", [(0x08, 0), (0x09, 1)], ids=["seconds", "minutes"])
def test_mbc3_seconds_written_while_halted_start_a_whole_second(register, first):
    """0.9 s into a second when halted: a write of the seconds alone forgets it."""
    now = [100.0]
    cart = mbc3(lambda: now[0])
    cart.write(0x0000, 0x0A, 0)
    now[0] += 0.9
    for select, value, wait in ((0x0C, 0x40, 5), (register, 0, 5), (0x0C, 0x00, 0.2)):
        cart.write(0x4000, select, 0)
        cart.write(0xA000, value, 0)
        now[0] += wait
    assert read_clock(cart, 0x08, now) == first
    now[0] += 0.75  # 0.95 s after the release
    assert read_clock(cart, 0x08, now) == first
    now[0] += 0.1
    assert read_clock(cart, 0x08, now) == 1


CLOCK = (1, 2, 3, 4, 0, 5, 6, 7, 8, 1)  # live, then latched


def trailer(words=CLOCK, saved_at=100, length=48):
    data = b"".join(w.to_bytes(4, "little") for w in words)
    return data + saved_at.to_bytes(length - 40, "little")


def clocks(cart):
    """The latched registers, then the running ones."""
    cart.write(0x0000, 0x0A, 0)
    shown = []
    for _ in range(2):
        for register in range(0x08, 0x0D):
            cart.write(0x4000, register, 0)
            shown.append(cart.read(0xA000, 0))
        cart.write(0x6000, 1, 0)
    return shown


@pytest.mark.parametrize("length", [48, 44])
@pytest.mark.parametrize("ram", [0x8000, 0x2000, 0x10000], ids=["its RAM", "less", "more"])
def test_mbc3_takes_the_clock_of_a_file_of_any_ram_size(ram, length):
    cart = mbc3(lambda: 160.0)
    fits = cart.load_ram(b"\x07" * ram + trailer(length=length))
    assert fits == (ram == 0x8000)
    assert cart.ram == b"\x07" * min(ram, 0x8000) + bytes(max(0, 0x8000 - ram))
    assert clocks(cart) == [5, 6, 7, 8, 1, 1, 3, 3, 4, 0]  # and a minute on


@pytest.mark.parametrize("length", [48, 44])
def test_mbc3_with_2_kib_knows_its_own_save(length):
    rom = bytearray(0x8000)
    rom[0x147], rom[0x149] = 0x10, 1
    cart = load_cartridge(bytes(rom))
    assert cart.load_ram(b"\x07" * 0x800 + trailer(length=length))
    assert cart.ram == b"\x07" * 0x800
    assert clocks(cart)[:5] == [5, 6, 7, 8, 1]


def test_mbc3_a_damaged_clock_has_only_the_bits_there_are():
    cart = mbc3(lambda: 100.0)
    assert cart.load_ram(bytes(0x8000) + trailer((0xFFFFFFFF,) * 10))
    assert clocks(cart) == [0x3F, 0x3F, 0x1F, 0xFF, 0xC1] * 2


def test_mbc3_files_that_are_not_its_save():
    cart = mbc3(lambda: 100.0)
    assert cart.load_ram(b"\x01" * 0x8000)  # bare RAM: nothing would be lost
    for size in (0, 0x2000, 0x7FFF, 0x8001, 0x8000 + 47, 0x8000 + 49, 0x10000):
        assert not cart.load_ram(b"\x02" * size)
        assert len(cart.ram) == 0x8000
    assert clocks(cart) == [0] * 10
    rom = bytearray(0x8000)
    rom[0x147], rom[0x149] = 0x13, 3  # no clock: a trailer means nothing to it
    assert not load_cartridge(bytes(rom)).load_ram(bytes(0x8000) + trailer())


@pytest.mark.parametrize("kind", [0x01, 0x05, 0x11, 0x19], ids=["MBC1", "MBC2", "MBC3", "MBC5"])
@pytest.mark.parametrize("size", [3, 5, 6, 8, 2.5])
def test_every_bank_of_an_odd_sized_image_is_reached(kind, size):
    """The next power of two decides the mask; past the end is $FF, as SameBoy has it."""
    rom = bytearray(int(size * 0x4000))
    for at in range(0, len(rom), 0x4000):
        rom[at] = at // 0x4000 + 1
    rom[0x147] = kind
    cart = load_cartridge(bytes(rom))
    whole = 4 if size < 4 else 8
    for bank in range(1, 16):
        cart.write(0x2100, bank, 0)
        assert cart.read(0x4000, 0) == (bank % whole + 1 if bank % whole < size else 0xFF)
    assert cart.read(0x7FFF, 0) == (0 if size == 8 else 0xFF)


def test_a_whole_image_is_left_as_it_is():
    for banks in (2, 4, 8, 512):
        rom = bytes(banks * 0x4000)
        assert load_cartridge(rom).rom == rom


def test_mmm01_the_menu_ends_the_image_whatever_its_size():
    rom = bytearray(0x60000)  # 24 banks
    menu = 0x60000 - 0x8000
    rom[menu + 0x104 : menu + 0x114] = LOGO
    rom[menu + 0x147], rom[menu], rom[menu + 0x4000] = 0x0B, 0x22, 0x33
    cart = load_cartridge(bytes(rom))
    assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0x22, 0x33)


def test_mmm01_starts_on_the_menu_in_the_last_32k():
    rom = bytearray(0x80000)
    menu = 0x80000 - 0x8000
    rom[menu + 0x104 : menu + 0x114] = LOGO
    rom[menu + 0x147] = 0x0B
    rom[0] = 0x11  # the first game's first byte
    rom[menu] = 0x22  # the menu's
    cart = load_cartridge(bytes(rom))
    assert isinstance(cart, MMM01)
    assert cart.read(0x0000, 0) == 0x22  # unmapped: the menu
    cart.write(0x0000, 0x40, 0)  # mapping enable
    assert cart.read(0x0000, 0) == 0x11  # mapped: the selected game (bank 0)
