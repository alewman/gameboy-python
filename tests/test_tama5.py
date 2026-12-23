# SPDX-License-Identifier: MIT
"""Bandai's TAMA5 cartridge, on images made here.

The answers come from other people's readings of real cartridges (cartridge/tama5.py names them),
not from a test program: these tests hold the code to them and show nothing about the hardware by
themselves. A test named ``assumed`` holds a choice of this board that no source gives.
"""

from __future__ import annotations

import copy

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.cartridge import TAMA5
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO
from gameboy_python.cartridge.tama5 import TAMA5_TRAILER

SECOND = 4_194_304
MINUTE = 60 * SECOND


def image() -> bytes:
    rom = bytearray(0x80000)
    for bank in range(32):
        rom[bank * 0x4000] = bank
    rom[0x104:0x114] = LOGO
    rom[0x147] = 0xFD
    rom[0x14D] = -sum(rom[0x134:0x14D]) - 0x19 & 0xFF
    return bytes(rom)


def locked() -> TAMA5:
    cart = load_cartridge(image())
    assert isinstance(cart, TAMA5)
    return cart


def tama5() -> TAMA5:
    cart = locked()
    cart.write(0xA001, 0x0A, 0)
    return cart


def put(cart: TAMA5, register: int, value: int, t: int | None = None) -> None:
    t = cart.clock.now if t is None else t
    cart.write(0xA001, register, t)
    cart.write(0xA000, value, t)


def run(cart: TAMA5, command: int, data: int | None = None, t: int | None = None) -> int:
    """A command as the readings give it; returns the byte that comes out."""
    if data is not None:
        put(cart, 4, data & 0x0F, t)
        put(cart, 5, data >> 4, t)
    put(cart, 6, command >> 4, t)
    put(cart, 7, command & 0x0F, t)
    out = 0
    for register in (0xD, 0xC):
        cart.write(0xA001, register, 0)
        nybble = cart.read(0xA000, 0)
        assert nybble & 0xF0 == 0xF0
        out = out << 4 | nybble & 0x0F
    return out


def rtc_put(cart: TAMA5, page: int, register: int, value: int) -> None:
    run(cart, 0x80 | page << 1, value << 4 | register)


def rtc_get(cart: TAMA5, page: int, register: int, t: int | None = None) -> int:
    return run(cart, 0x81 | page << 1, register, t)


def set_time(cart: TAMA5, digits: str) -> None:
    """``digits``: year, month, day, day of the week, hours, minutes, seconds, high first."""
    for register, digit in enumerate(reversed(digits.replace(" ", ""))):
        rtc_put(cart, 0, register, int(digit, 16))


def time(cart: TAMA5, t: int) -> str:
    d = "".join(f"{rtc_get(cart, 0, r, t):X}" for r in reversed(range(13)))
    return f"{d[:2]} {d[2:4]} {d[4:6]} {d[6]} {d[7:9]} {d[9:11]} {d[11:]}"


# -- the connector -------------------------------------------------------------------


def test_nothing_answers_before_register_a_is_chosen():
    cart = locked()
    put(cart, 0, 5, 0)
    assert cart.read(0xA000, 0) == cart.read(0xA001, 0) == 0xF0
    assert cart.read(0x4000, 0) == 0
    cart.write(0xA001, 0x0A, 0)
    assert cart.read(0xA000, 0) == 0xF1


def test_rom_banks():
    cart = tama5()
    assert cart.read(0x4000, 0) == 0  # assumed
    for bank in range(32):
        put(cart, 0, 0xF0 | bank & 0x0F)
        put(cart, 1, 0xFE | bank >> 4)
        assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0, bank)
    cart.write(0x2000, 3, 0)  # nothing is there
    assert cart.read(0x4000, 0) == 31
    assert cart.read(0xC000, 0) is None


def test_ram_bytes():
    cart = tama5()
    for i in range(32):
        run(cart, i, 0xE0 - i)
    assert cart.ram == bytes(0xE0 - i for i in range(32))
    assert [run(cart, 0x20 + i) for i in range(32)] == [0xE0 - i for i in range(32)]


def test_only_a_write_to_register_7_runs_a_command():
    cart = tama5()
    run(cart, 0x13, 0x55)
    put(cart, 4, 1)
    put(cart, 6, 0)
    assert cart.ram[3] == 0 and cart.ram[0x13] == 0x55
    put(cart, 7, 3)
    assert cart.ram[3] == 0x51


def test_commands_70_to_7f_come_back():
    cart = tama5()
    assert [run(cart, c) for c in (0x70, 0x7A)] == [0x70, 0x7A]


# -- the clock -----------------------------------------------------------------------


def test_only_the_wired_bits_are_kept():
    cart = tama5()
    run(cart, 0x40)
    got = []
    for page in range(4):
        for register in range(16):
            rtc_put(cart, page, register, 0xF)
        got.append([rtc_get(cart, page, register) for register in range(16)])
    assert got[0] == [15, 7, 15, 7, 15, 3, 7, 15, 3, 15, 1, 15, 15, 0, 0, 0]
    assert got[1] == [0, 0, 15, 7, 15, 3, 7, 15, 3, 0, 1, 3, 0, 0, 0, 0]
    assert got[2] == got[3] == [15] * 13 + [0] * 3
    assert not cart.clock.counting  # $D, the page register, takes no direct write


@pytest.mark.parametrize(
    "leap, before, after",
    [(1, "97 01 31 6 23 59 59", "97 02 01 0 00 00 00"),
     (1, "97 02 28 0 23 59 59", "97 03 01 1 00 00 00"),
     (0, "96 02 28 0 23 59 59", "96 02 29 1 00 00 00"),
     (0, "96 02 29 0 23 59 59", "96 03 01 1 00 00 00"),
     (1, "97 04 30 0 09 59 59", "97 04 30 0 10 00 00"),
     (1, "97 04 30 0 23 59 59", "97 05 01 1 00 00 00"),
     (1, "97 11 30 0 23 59 59", "97 12 01 1 00 00 00"),
     (1, "99 12 31 5 23 59 59", "00 01 01 6 00 00 00"),
     (1, "F9 12 31 5 23 59 59", "20 01 01 6 00 00 00"),
     (1, "97 04 30 0 19 09 08", "97 04 30 0 19 09 09")],
)  # fmt: skip
def test_the_time_goes_on(leap, before, after):
    cart = tama5()
    rtc_put(cart, 1, 0xB, leap)
    set_time(cart, before)
    assert time(cart, SECOND - 1) == before
    assert time(cart, SECOND) == after
    assert rtc_get(cart, 1, 0xB) == (leap + (before[3:8] == "12 31")) % 4


@pytest.mark.parametrize(
    "before, after",
    [("09", "10"), ("0A", "0B"), ("0B", "16"), ("0C", "0D"), ("0D", "14"), ("0E", "0F"),
     ("0F", "12"), ("59", "00"), ("69", "70"), ("79", "20")],
)  # fmt: skip
def test_minutes_that_no_clock_shows(before, after):
    """endrift's readings of a cartridge, 2022."""
    cart = tama5()
    set_time(cart, f"97 04 10 0 00 {before} 59")
    hour = "01" if before in ("59", "79") else "00"
    assert time(cart, SECOND) == f"97 04 10 0 {hour} {after} 00"


def test_twelve_hour_mode():
    cart = tama5()
    rtc_put(cart, 1, 0xA, 0)
    set_time(cart, "97 04 10 0 31 59 59")  # 11 PM: tens digit 0b11
    assert run(cart, 0x47) == 0x23
    assert time(cart, SECOND) == "97 04 11 1 12 00 00"
    set_time(cart, "97 04 10 0 11 59 59")
    assert time(cart, 2 * SECOND) == "97 04 10 0 32 00 00"  # 12 PM
    assert run(cart, 0x47) == 0x12
    run(cart, 0x45, 0x21)  # assumed: this command takes 0-23 in either mode
    assert time(cart, 2 * SECOND) == "97 04 10 0 29 00 00" and run(cart, 0x47) == 0x21


def test_the_processors_own_commands():
    cart = tama5()
    run(cart, 0x44, 0x37)
    run(cart, 0x45, 0x21)
    assert (run(cart, 0x46), run(cart, 0x47)) == (0x37, 0x21)
    assert time(cart, 5 * SECOND) == "00 01 01 0 21 37 05"
    run(cart, 0x41)  # seconds to 0
    assert time(cart, 6 * SECOND - 1) == "00 01 01 0 21 37 00"
    run(cart, 0x40)
    assert time(cart, 60 * SECOND) == "00 01 01 0 21 37 00"
    run(cart, 0x41)
    assert time(cart, 61 * SECOND) == "00 01 01 0 21 37 01"
    run(cart, 0x51)
    assert cart.clock.alarm_on
    run(cart, 0x50)
    assert not cart.clock.alarm_on
    run(cart, 0x20, 0)
    out = run(cart, 0x43, 0x99)
    assert out == run(cart, 0x4F) == 0  # assumed: the answer stays as it was


# -- persistence ---------------------------------------------------------------------


def used() -> TAMA5:
    cart = tama5()
    put(cart, 0, 9)
    run(cart, 0x1F, 0xAB)
    set_time(cart, "97 04 10 3 21 37 58")
    rtc_put(cart, 2, 12, 7)
    run(cart, 0x51)
    run(cart, 0x3F)
    cart.tick_to(SECOND + 5)
    return cart


def test_a_state_goes_on_where_it_was():
    cart, other = used(), locked()
    other.load_state(cart.save_state())
    assert other.save_state() == cart.save_state()
    assert vars(other.clock) == vars(cart.clock)
    assert (other.read(0x4000, 0), other.read(0xA000, 0)) == (9, 0xFB)
    assert time(other, 2 * SECOND) == "97 04 10 3 21 38 00"
    with pytest.raises(ValueError):
        other.load_state(cart.save_state()[:-1])


def test_a_save_survives_a_restart():
    cart = used()
    data = cart.save_ram()
    assert cart.header.has_battery and len(data) == 32 + TAMA5_TRAILER
    after = tama5()
    assert after.load_ram(data)
    assert run(after, 0x3F) == 0xAB and rtc_get(after, 2, 12) == 7 and after.clock.alarm_on
    assert time(after, SECOND - 6) == "97 04 10 3 21 37 59"  # the part of a second is kept
    assert time(after, SECOND - 5) == "97 04 10 3 21 38 00"
    after = tama5()
    assert not after.load_ram(bytes(32) + b"x" * TAMA5_TRAILER)  # somebody else's trailer
    assert not after.load_ram(data[:-1])  # cut short
    assert after.load_ram(data[:32]) and not after.load_ram(data[:31])
    assert time(after, 0) == "00 01 01 0 00 00 00"
    run(cart, 0x40)
    after.load_ram(cart.save_ram())
    assert not after.clock.counting


def test_the_clock_goes_on_after_a_power_cycle():
    cart = used()
    cart.tick_to(SECOND - 5)  # a new board counts from 0
    assert time(cart, SECOND - 5) == "97 04 10 3 21 38 00"


def test_moved_to_a_second_board():
    """The host brings the clock up to the old board's time first; without that the time since the
    last command is lost, a limit docs/cartridge.md states."""
    for told, after in ((True, "05"), (False, "02")):
        cart = tama5()
        set_time(cart, "97 04 10 3 21 37 00")
        old = GameBoy(cart)
        old.t = 3 * SECOND  # three seconds in which the game gives no command
        if told:
            cart.tick_to(old.t)
        assert GameBoy(cart).t < SECOND
        assert time(cart, 2 * SECOND) == f"97 04 10 3 21 37 {after}"


def test_a_copy_of_the_board_carries_the_chip():
    gb = GameBoy(used())
    twin = copy.deepcopy(gb)
    twin.cartridge.tick_to(MINUTE)
    assert twin.cartridge.save_state() != gb.cartridge.save_state() == used().save_state()
