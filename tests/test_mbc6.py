# SPDX-License-Identifier: MIT
"""MBC6 and its flash, on images made here.

The answers come from documents and from another person's readings of a real cartridge
(cartridge/mbc6.py names them), not from a test program: these tests hold the code to them and
show nothing about the hardware by themselves. A test named ``assumed`` holds a choice of this
board that no source gives.
"""

from __future__ import annotations

import copy

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.cartridge import MBC6
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO
from gameboy_python.cartridge.mbc6 import MBC6_TRAILER

SECTOR = 128 * 1024


def image() -> bytes:
    """1 MiB whose every 8 KiB bank starts with its own number, with a good header."""
    rom = bytearray(0x100000)
    for bank in range(128):
        rom[bank * 0x2000] = bank
    rom[0x104:0x114] = LOGO
    rom[0x147], rom[0x149] = 0x20, 3
    rom[0x14D] = -sum(rom[0x134:0x14D]) - 0x19 & 0xFF
    return bytes(rom)


def mbc6() -> MBC6:
    cart = load_cartridge(image())
    assert isinstance(cart, MBC6)
    return cart


def flash(write_enable: bool = True) -> MBC6:
    """A cartridge with the flash enabled and shown in both windows."""
    cart = mbc6()
    cart.write(0x0C00, 1, 0)
    cart.write(0x1000, int(write_enable), 0)
    cart.write(0x2800, 8, 0)
    cart.write(0x3800, 8, 0)
    return cart


def poke(cart: MBC6, address: int, value: int, window: int = 0) -> None:
    """Write a flash address through window A (0) or B (1)."""
    cart.write(0x2000 + 0x1000 * window, address >> 13, 0)
    cart.write(0x4000 + 0x2000 * window | address & 0x1FFF, value, 0)


def peek(cart: MBC6, address: int, window: int = 0) -> int:
    cart.write(0x2000 + 0x1000 * window, address >> 13, 0)
    return cart.read(0x4000 + 0x2000 * window | address & 0x1FFF, 0)


def command(cart: MBC6, *values: int, window: int = 0, last: int = 0x5555) -> None:
    for i, value in enumerate(values):
        poke(cart, 0x5555, 0xAA, window)
        poke(cart, 0x2AAA, 0x55, window)
        poke(cart, last if i else 0x5555, value, window)


def program(cart: MBC6, base: int, data: bytes, hidden: bool = False) -> None:
    command(cart, *((0x60, 0xE0) if hidden else (0xA0,)))
    for i, value in enumerate(data):
        poke(cart, base + i, value)
    poke(cart, base + 127, 0)


BLOCK = bytes(range(0x7F, 0xFF))  # $F0 is data until the block is full


# -- banks ---------------------------------------------------------------------------


def test_the_two_rom_windows_move_apart():
    cart = mbc6()
    assert (cart.read(0x4000, 0), cart.read(0x6000, 0)) == (2, 3)  # assumed
    for bank in range(128):
        cart.write(0x2000 + bank * 16, bank, 0)
        cart.write(0x3000 + bank * 16, 127 - bank, 0)
        assert [cart.read(a, 0) for a in (0, 0x4000, 0x6000)] == [0, bank, 127 - bank]
    assert cart.read(0xC000, 0) is None


def test_a_rom_bank_with_bit_7_reads_nothing():
    cart = mbc6()
    cart.write(0x2000, 0x85, 0)
    cart.write(0x3000, 5, 0)
    assert (cart.read(0x4000, 0), cart.read(0x6000, 0)) == (0xFF, 5)


def test_the_two_ram_windows():
    cart = mbc6()
    cart.write(0xA000, 1, 0)
    assert cart.read(0xA000, 0) == 0xFF and not any(cart.ram)
    cart.write(0x03FF, 0x0A, 0)
    for bank in range(8):
        cart.write(0x07FF, bank, 0)
        cart.write(0xA123, 0x10 + bank, 0)
        cart.write(0x0BFF, bank | 0xF8, 0)
        assert cart.read(0xB123, 0) == cart.ram[bank * 0x1000 + 0x123] == 0x10 + bank
    cart.write(0x0800, 2, 0)
    cart.write(0xB000, 0x77, 0)
    assert (cart.read(0xA123, 0), cart.read(0xB123, 0)) == (0x17, 0x12)
    assert cart.ram[0x2000] == 0x77
    cart.write(0x0000, 0, 0)
    assert cart.read(0xB000, 0) == 0xFF
    assert cart.save_ram() == bytes(cart.ram)


@pytest.mark.parametrize("value, shown", [(0x00, 5), (0x08, 0xFF), (0xC6, 5)])
def test_assumed_only_bit_3_selects_the_flash(value, shown):
    cart = mbc6()
    cart.write(0x0C00, 1, 0)
    for window in (0, 0x1000):
        cart.write(0x2000 + window, 5, 0)
        cart.write(0x2800 + window, value, 0)
        assert cart.read(0x4000 + 2 * window, 0) == shown


def test_the_flash_needs_its_enable():
    cart = flash()
    cart.write(0x0C00, 0xFE, 0)
    command(cart, 0x90)
    cart.flash.data[0] = 0x12
    assert peek(cart, 0) == 0xFF
    cart.write(0x0C00, 0x01, 0)
    assert peek(cart, 0) == 0x12  # the command was not heard


# -- commands ------------------------------------------------------------------------


@pytest.mark.parametrize("window", [0, 1])
def test_identity(window):
    cart = flash(write_enable=False)
    command(cart, 0x90, window=window)
    assert [peek(cart, 0x30 + i, window) for i in (0, 1)] == [0xC2, 0x81]
    poke(cart, 0x1234, 0xF0, window)
    assert peek(cart, 0, window) == 0xFF


@pytest.mark.parametrize(
    "steps",
    [[(0x5555, 0xAA), (0x5555, 0x90)], [(0x5554, 0xAA), (0x2AAA, 0x55), (0x5555, 0x90)],
     [(0x5555, 0xAA), (0x2AAB, 0x55), (0x5555, 0x90)],
     [(0x5555, 0xAA), (0x2AAA, 0x55), (0x5556, 0x90)],
     [(0x5555, 0xAA), (0x2AAA, 0x55), (0x0000, 0xF0), (0x5555, 0x90)]],
)  # fmt: skip
def test_a_broken_sequence_is_no_command(steps):
    cart = flash()
    for address, value in steps:
        poke(cart, address, value)
    assert peek(cart, 0) == 0xFF
    assert cart.flash.mode == 0


def test_a_wrong_second_byte_ends_the_pair():
    cart = flash()
    cart.flash.data[:] = bytes(0x100000)
    command(cart, 0x80, 0x90)
    command(cart, 0x10)
    assert not any(cart.flash.data) and cart.flash.mode == 0


def test_programming_a_block():
    cart = flash()
    program(cart, 0x4_0080, BLOCK)
    assert peek(cart, 0) == 0x80  # finished
    poke(cart, 0, 0xF0)
    assert cart.flash.data[0x4_0080:0x4_0100] == BLOCK
    assert cart.flash.data.count(0xFF) == 0x100000 - 128
    program(cart, 0x4_0080, b"\x0f" * 128)
    poke(cart, 0, 0xF0)
    assert cart.flash.data[0x4_0080:0x4_0100] == bytes(b & 0x0F for b in BLOCK)  # bits only clear


def test_a_block_is_stored_by_the_write_after_its_last_byte():
    cart = flash()
    command(cart, 0xA0)
    for i in range(128):
        poke(cart, 0x4_0000 + i, 0)
    assert set(cart.flash.data) == {0xFF}
    poke(cart, 0x4_0000, 0)  # not the last address
    assert set(cart.flash.data) == {0xFF}
    poke(cart, 0x4_007F, 0xF0)  # $F0 leaves instead
    assert set(cart.flash.data) == {0xFF} and cart.flash.mode == 0


def test_erasing_a_sector_and_the_chip():
    cart = flash()
    cart.flash.data[:] = bytes(0x100000)
    cart.flash.hidden[:] = bytes(256)
    command(cart, 0x80, 0x30, last=2 * SECTOR + 0x123)
    assert peek(cart, 5) == 0x80
    poke(cart, 0, 0xF0)
    data = cart.flash.data
    assert [i for i in range(8) if data[i * SECTOR]] == [2]
    assert data.count(0xFF) == SECTOR
    command(cart, 0x80, 0x10)
    poke(cart, 0, 0xF0)
    assert data.count(0xFF) == 0x100000 and not any(cart.flash.hidden)


def test_sector_0_has_two_locks():
    """The write enable and the chip's own lasting protection; the other sectors have none."""
    cart = flash(write_enable=False)
    cart.flash.data[:] = bytes(0x100000)

    def erased(*values: int, last: int = 0x5555) -> list[int]:
        command(cart, *values, last=last)
        poke(cart, 0, 0xF0)
        got = [i for i in range(8) if cart.flash.data[i * SECTOR]]
        cart.flash.data[:] = bytes(0x100000)
        return got

    assert erased(0x80, 0x30, last=0) == []
    assert erased(0x80, 0x30, last=SECTOR) == [1]
    assert erased(0x80, 0x10) == [1, 2, 3, 4, 5, 6, 7]
    command(cart, 0x60, 0x20)  # protecting needs the write enable too
    poke(cart, 0, 0xF0)
    assert not cart.flash.protected
    cart.write(0x1FFF, 1, 0)
    assert erased(0x80, 0x30, last=0) == [0]
    command(cart, 0x60, 0x20)
    assert peek(cart, 0) == 0x82
    poke(cart, 0, 0xF0)
    assert erased(0x80, 0x30, last=0) == []
    cart.flash.data[:] = b"\xff" * 0x100000
    program(cart, 0, BLOCK)
    poke(cart, 0, 0xF0)
    assert cart.flash.data[0] == 0xFF
    command(cart, 0x60, 0x40)
    assert peek(cart, 0) == 0x80
    poke(cart, 0, 0xF0)
    program(cart, 0, BLOCK)
    assert cart.flash.data[:128] == BLOCK


def test_the_hidden_bytes():
    cart = flash()
    program(cart, 0x80, BLOCK, hidden=True)
    poke(cart, 0, 0xF0)
    assert set(cart.flash.data) == {0xFF}
    command(cart, 0x77, 0x77)
    assert bytes(peek(cart, i) for i in range(256)) == b"\xff" * 128 + BLOCK
    poke(cart, 0, 0xF0)
    assert peek(cart, 0x80) == 0xFF
    cart.write(0x1000, 0, 0)
    for change in ((0x60, 0x04), None):
        if change:
            command(cart, *change)
        else:
            program(cart, 0, BLOCK, hidden=True)
        poke(cart, 0, 0xF0)
        assert cart.flash.hidden == b"\xff" * 128 + BLOCK
    cart.write(0x1000, 1, 0)
    command(cart, 0x60, 0x04)
    assert set(cart.flash.hidden) == {0xFF}


# -- persistence ---------------------------------------------------------------------


def half_way() -> MBC6:
    """Every register away from its power-on value, in the middle of a block."""
    cart = flash()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x0400, 5, 0)
    cart.write(0x0800, 6, 0)
    cart.write(0xB000, 0x99, 0)
    command(cart, 0x60, 0x20)
    poke(cart, 0, 0xF0)
    program(cart, 0x80, BLOCK, hidden=True)
    poke(cart, 0, 0xF0)
    command(cart, 0x60, 0xE0)
    for i in range(127):
        poke(cart, i, i)
    return cart


def test_a_state_goes_on_where_it_was():
    cart, other = half_way(), mbc6()
    other.load_state(cart.save_state())
    assert other.save_state() == cart.save_state()
    assert vars(other.flash) == vars(cart.flash)
    assert other.read(0xB000, 0) == 0x99
    poke(other, 0x7F, 127)
    poke(other, 0x7F, 0)
    assert other.flash.hidden == bytes(range(128)) + BLOCK
    assert set(other.flash.data) == {0xFF}
    with pytest.raises(ValueError):
        other.load_state(cart.save_state()[:-1])


def test_a_save_survives_a_restart():
    cart = half_way()
    data = cart.save_ram()
    assert len(data) == 0x8000 + MBC6_TRAILER
    after = mbc6()
    assert after.load_ram(data)
    assert after.ram == cart.ram and after.flash.protected
    assert (after.flash.data, after.flash.hidden) == (cart.flash.data, cart.flash.hidden)
    # somebody else's trailer
    assert not after.load_ram(bytes(0x8000) + b"x" * MBC6_TRAILER)
    assert not any(after.ram) and after.flash.hidden == cart.flash.hidden
    assert after.load_ram(bytes(0x8000)) and not after.load_ram(bytes(0x7FFF))
    assert not after.load_ram(data[:-1])


def test_a_copy_of_the_board_carries_the_chip():
    gb = GameBoy(half_way())
    twin = copy.deepcopy(gb)
    assert twin.cartridge.save_state() == gb.cartridge.save_state()
    twin.cartridge.flash.data[0] = 0
    assert gb.cartridge.flash.data[0] == 0xFF
