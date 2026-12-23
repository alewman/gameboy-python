# SPDX-License-Identifier: MIT
"""MBC7, on images made here.

The answers come from documents and from other people's readings of real cartridges
(cartridge/mbc7.py names them), not from a test program: these tests hold the code to them and
show nothing about the hardware by themselves. A test named ``assumed`` holds a choice of this
board that no source gives.
"""

from __future__ import annotations

import copy

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.cartridge import MBC7
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO

EWEN, EWDS, ERAL, WRAL = 0b0011000000, 0b0000000000, 0b0010000000, 0b0001000000
READ, WRITE, ERASE = 0b1000000000, 0b0100000000, 0b1100000000
MS = 4194.304


def image(banks: int = 64) -> bytes:
    """A ROM whose every bank starts with its own number, with a good header."""
    rom = bytearray(banks * 0x4000)
    for bank in range(banks):
        rom[bank * 0x4000] = bank
    rom[0x104:0x114] = LOGO
    rom[0x147] = 0x22
    rom[0x14D] = -sum(rom[0x134:0x14D]) - 0x19 & 0xFF
    return bytes(rom)


def closed(banks: int = 64) -> MBC7:
    cart = load_cartridge(image(banks))
    assert isinstance(cart, MBC7)
    return cart


def mbc7(banks: int = 64) -> MBC7:
    cart = closed(banks)
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 0x40, 0)
    return cart


def shift(cart: MBC7, value: int, bits: int, t: int = 0) -> int:
    """Clock ``bits`` of ``value`` in, high one first; returns what DO gave after each clock."""
    out = 0
    for i in reversed(range(bits)):
        di = (value >> i & 1) << 1
        cart.write(0xA080, 0x80 | di, t)
        cart.write(0xA080, 0xC0 | di, t)
        out = out << 1 | cart.read(0xA080, t) & 1
    return out


def send(cart: MBC7, command: int, data: int | None = None, t: int = 0) -> None:
    """One instruction as the games send it: CS up, a 0, the start bit, ten bits, then the data;
    CS down at the end."""
    cart.write(0xA080, 0x00, t)
    cart.write(0xA080, 0x80, t)
    shift(cart, command | 0x400, 12, t)
    if data is not None:
        shift(cart, data, 16, t)
    cart.write(0xA080, 0x00, t)


def fetch(cart: MBC7, address: int, t: int = 0, words: int = 1) -> int:
    cart.write(0xA080, 0x00, t)
    cart.write(0xA080, 0x80, t)
    shift(cart, 0x400 | READ | address, 12, t)
    assert cart.read(0xA080, t) & 1 == 0  # the dummy bit
    value = shift(cart, 0, 16 * words, t)
    cart.write(0xA080, 0x00, t)
    return value


# -- banks and the two locks ---------------------------------------------------------


def test_rom_banks():
    cart = closed(128)
    assert cart.read(0x4000, 0) == 1
    for bank in range(128):
        cart.write(0x2000 + bank * 0x40, bank, 0)
        assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0, bank)  # 0 stays 0: assumed
    cart.write(0x3FFF, 0x85, 0)
    assert cart.read(0x4000, 0) == 5
    cart.write(0x6000, 9, 0)
    assert cart.read(0x4000, 0) == 5
    assert cart.read(0xC000, 0) is None


@pytest.mark.parametrize(
    "first, second, open_", [(0x0A, 0x40, True), (0x0A, 0x00, False), (0x00, 0x40, False),
                             (0x0B, 0x40, False), (0x0A, 0x41, False)],
)  # fmt: skip
def test_the_registers_need_both_enables(first, second, open_):
    cart = closed()
    assert cart.read(0xA060, 0) == 0xFF
    cart.write(0x1FFF, first, 0)
    cart.write(0x5FFF, second, 0)
    cart.write(0xA000, 0x55, 0)
    cart.write(0xA010, 0xAA, 0)
    assert cart.read(0xA060, 0) == (0x00 if open_ else 0xFF)
    assert cart.latched is open_
    cart.write(0xA080, 0x80, 0)
    assert cart.eeprom.cs is open_


def test_only_address_bits_4_to_7_choose_a_register():
    cart = mbc7()
    assert [cart.read(0xAF0F | r << 4, 0) for r in (0, 1, 6, 7, 9, 15)] == [255, 255, 0] + [255] * 3
    assert {cart.read(0xB000 | r << 4, 0) for r in range(16)} == {0xFF}
    cart.write(0xB080, 0x80, 0)
    assert not cart.eeprom.cs
    cart.write(0xAF8F, 0x80, 0)
    assert cart.eeprom.cs


# -- the tilt sensor -----------------------------------------------------------------


def sample(cart: MBC7) -> tuple[int, int]:
    x0, x1, y0, y1 = (cart.read(0xA020 + 16 * i, 0) for i in range(4))
    return x0 | x1 << 8, y0 | y1 << 8


def test_the_sensor_is_latched_once_for_each_erase():
    cart = mbc7()
    assert sample(cart) == (0x8000, 0x8000)
    cart.write(0xA010, 0xAA, 0)
    assert sample(cart) == (0x81D0, 0x81D0)  # lying flat: the neutral default
    cart.tilt_x, cart.tilt_y = 0x70, 0x38
    cart.write(0xA010, 0xAA, 0)
    assert sample(cart) == (0x81D0, 0x81D0)
    cart.write(0xA000, 0x54, 0)
    assert sample(cart) == (0x81D0, 0x81D0)
    cart.write(0xA000, 0x55, 0)
    assert sample(cart) == (0x8000, 0x8000)
    cart.write(0xA010, 0xAB, 0)
    assert sample(cart) == (0x8000, 0x8000)
    cart.write(0xA010, 0xAA, 0)
    assert sample(cart) == (0x8160, 0x8208)  # X falls to the right, Y rises to the top


def test_the_sensor_wraps_at_16_bits():
    cart = mbc7()
    cart.tilt_x, cart.tilt_y = 0x81D1, 0x7E30
    cart.write(0xA010, 0xAA, 0)
    assert sample(cart) == (0xFFFF, 0x0000)


# -- the EEPROM ----------------------------------------------------------------------


def test_the_pins_read_back():
    cart = mbc7()
    for pins in (0x00, 0x80, 0x82, 0xC2, 0x02, 0x40):
        cart.write(0xA080, pins | 0x3D, 0)
        assert cart.read(0xA080, 0) & 0xFE == pins
        cart.write(0xA080, 0, 0)


def test_assumed_an_idle_do_reads_1():
    cart = mbc7()
    assert cart.read(0xA080, 0) == 0x01
    cart.write(0xA080, 0x80, 0)
    assert cart.read(0xA080, 0) == 0x81


def test_write_then_read_a_word():
    cart = mbc7()
    assert fetch(cart, 5) == 0xFFFF
    send(cart, EWEN)
    send(cart, WRITE | 5, 0xA35C)
    late = int(5 * MS)
    assert fetch(cart, 5, late) == 0xA35C
    assert fetch(cart, 4, late) == fetch(cart, 6, late) == 0xFFFF
    assert cart.save_ram()[8:14] == b"\xff\xff\x5c\xa3\xff\xff"


def test_a_read_goes_on_with_the_next_word_and_wraps():
    cart = mbc7()
    cart.ram[0:2], cart.ram[252:256] = b"\x34\x12", b"\xbc\x9a\xf0\xde"
    assert fetch(cart, 126, words=3) == 0x9ABC_DEF0_1234


def test_the_start_bit_may_follow_any_number_of_zeros():
    cart = mbc7()
    cart.ram[6:8] = b"\x22\x11"
    for zeros in (0, 1, 5):
        cart.write(0xA080, 0x80, 0)
        shift(cart, 0x400 | READ | 3, 11 + zeros)
        assert shift(cart, 0, 16) == 0x1122
        cart.write(0xA080, 0x00, 0)


def test_nothing_is_written_until_enabled():
    cart = mbc7()
    cart.ram[:] = bytes(256)
    for disable in (None, EWDS):
        if disable is not None:
            send(cart, EWEN)
            send(cart, disable)
        send(cart, WRITE | 1, 0x1234)
        send(cart, ERASE | 1)
        send(cart, ERAL)
        send(cart, WRAL, 0x1234)
        assert cart.ram == bytes(256)
        assert not cart.eeprom.busy(0)


@pytest.mark.parametrize(
    "command, data, ms, changed, word",
    [(WRITE | 2, 0xBEEF, 4, {2}, 0xBEEF), (ERASE | 2, None, 4, {2}, 0xFFFF),
     (ERAL, None, 8, set(range(128)), 0xFFFF), (WRAL, 0xBEEF, 16, set(range(128)), 0xBEEF)],
)  # fmt: skip
def test_programming(command, data, ms, changed, word):
    """What it changes, that CS's fall starts it, and that DO tells when it is done."""
    cart = mbc7()
    cart.ram[:] = bytes(256)
    send(cart, EWEN)
    cart.write(0xA080, 0x80, 0)
    shift(cart, command | 0x400, 11)
    if data is not None:
        shift(cart, data, 16)
    assert cart.ram == bytes(256)
    start = 1000
    cart.write(0xA080, 0x00, start)
    got = [cart.ram[2 * i] | cart.ram[2 * i + 1] << 8 for i in range(128)]
    assert got == [word if i in changed else 0 for i in range(128)]
    cart.write(0xA080, 0x80, start)
    assert cart.read(0xA080, int(start + (ms - 0.1) * MS)) == 0x80
    assert cart.read(0xA080, int(start + (ms + 0.1) * MS)) == 0x81


def test_an_instruction_cut_short_does_nothing():
    cart = mbc7()
    send(cart, EWEN)
    cart.write(0xA080, 0x80, 0)
    shift(cart, 0x400 | WRITE | 2, 11)
    shift(cart, 0, 15)
    cart.write(0xA080, 0x00, 0)
    assert set(cart.ram) == {0xFF} and not cart.eeprom.busy(0)


def test_assumed_a_busy_chip_loses_the_clocks():
    cart = mbc7()
    send(cart, EWEN)
    send(cart, WRITE | 1, 0x1111)
    send(cart, WRITE | 2, 0x2222, t=100)
    assert fetch(cart, 1, int(5 * MS)) == 0x1111 and fetch(cart, 2, int(5 * MS)) == 0xFFFF


def test_di_counts_only_as_the_clock_rises_with_cs_high():
    cart = mbc7()
    cart.write(0xA080, 0xC2, 0)  # CS and CLK together: no edge for the chip (assumed)
    cart.write(0xA080, 0xC0, 0)
    cart.write(0xA080, 0xC2, 0)
    cart.write(0xA080, 0x82, 0)
    assert cart.eeprom.phase == 0
    cart.write(0xA080, 0xC2, 0)
    assert cart.eeprom.phase == 1


def test_the_two_sizes():
    """The Kirbys' 93LC56 ignores the top address bit; Command Master (16 Mbit) has a 93LC66."""
    small, large = mbc7(64), mbc7(128)
    assert (len(small.save_ram()), len(large.save_ram())) == (256, 512)
    for cart in (small, large):
        send(cart, EWEN)
        send(cart, WRITE | 0x83, 0x4567)
    late = int(5 * MS)
    assert fetch(small, 3, late) == 0x4567
    assert (fetch(large, 3, late), fetch(large, 0x83, late)) == (0xFFFF, 0x4567)


# -- persistence ---------------------------------------------------------------------


def busy_cart() -> MBC7:
    """Every register away from its power-on value, in the middle of a word."""
    cart = mbc7()
    cart.write(0x2000, 7, 0)
    cart.tilt_x, cart.tilt_y = -5, 9
    cart.write(0xA010, 0xAA, 0)
    send(cart, EWEN)
    send(cart, WRITE | 9, 0x1357)
    late = int(5 * MS)
    cart.write(0xA080, 0x80, late)
    shift(cart, 0x400 | READ | 9, 11, late)
    shift(cart, 1, 6, late)
    return cart


def test_a_state_goes_on_where_it_was():
    cart, other = busy_cart(), closed()
    other.load_state(cart.save_state())
    assert other.save_state() == cart.save_state()
    assert vars(other.eeprom) == vars(cart.eeprom)
    late = int(6 * MS)
    for c in (cart, other):
        assert (c.read(0x4000, 0), sample(c), c.tilt_x) == (7, (0x81D5, 0x81D9), -5)
        c.tilt_x = 50
        c.write(0xA010, 0xAA, late)
        assert sample(c) == (0x81D5, 0x81D9)  # still latched
        assert shift(c, 0, 10, late) == 0x1357 & 0x3FF
    assert other.ram is other.eeprom.data
    with pytest.raises(ValueError):
        other.load_state(cart.save_state()[:-1])


def test_a_save_survives_a_restart():
    cart = busy_cart()
    after = mbc7()
    after.load_ram(cart.save_ram())
    assert fetch(after, 9) == 0x1357
    send(after, WRITE | 9, 0)  # the write enable is off again
    assert fetch(after, 9) == 0x1357


def test_a_copy_of_the_board_carries_the_chip():
    gb = GameBoy(busy_cart())
    twin = copy.deepcopy(gb)
    assert twin.cartridge.save_state() == gb.cartridge.save_state()
    twin.cartridge.ram[0] ^= 1
    assert twin.cartridge.eeprom.data[0] != gb.cartridge.eeprom.data[0]
