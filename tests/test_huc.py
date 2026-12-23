# SPDX-License-Identifier: MIT
"""HuC1, HuC3 and Mani's MMM01 cartridges, on images made here.

The answers come from documents and from other people's readings of real cartridges
(cartridge/huc.py names both), not from a test program: these tests hold the code to them and show
nothing about the hardware by themselves. A test named ``stand_in`` holds a choice of this board
that no source gives.
"""

from __future__ import annotations

import copy
import zipfile

import pytest

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.__main__ import main
from gameboy_python.cartridge import MBC1, MBC3, MMM01, HuC1, HuC3
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO
from gameboy_python.cartridge.huc import CLOCK_RANGE, HUC3_TRAILER, MINUTE_T
from gameboy_python.frontend import Console


def image(kind: int, banks: int = 64, ram: int = 3) -> bytearray:
    """A ROM whose every bank starts with its own number, with a good header."""
    rom = bytearray(banks * 0x4000)
    for bank in range(banks):
        rom[bank * 0x4000] = bank & 0xFF
    put_header(rom, 0, kind, ram)
    return rom


def put_header(rom: bytearray, at: int, kind: int, ram: int = 0) -> None:
    rom[at + 0x104 : at + 0x114] = LOGO
    rom[at + 0x147], rom[at + 0x149] = kind, ram
    rom[at + 0x14D] = -sum(rom[at + 0x134 : at + 0x14D]) - 0x19 & 0xFF


def huc1() -> HuC1:
    cart = load_cartridge(bytes(image(0xFF)))
    assert isinstance(cart, HuC1)
    return cart


def huc3(banks: int = 128) -> HuC3:
    cart = load_cartridge(bytes(image(0xFE, banks)))
    assert isinstance(cart, HuC3)
    return cart


# -- both chips ----------------------------------------------------------------------


@pytest.mark.parametrize("kind", [0xFE, 0xFF])
def test_a_type_byte_without_a_good_header_is_refused(kind):
    """$FF and $FE are what an image without a header shows by chance (Sachen's multicarts)."""
    rom = image(kind)
    rom[0x14D] ^= 1
    with pytest.raises(NotImplementedError):
        load_cartridge(bytes(rom))


@pytest.mark.parametrize("make, banks", [(huc1, 64), (huc3, 128)])
def test_rom_banks(make, banks):
    cart = make()
    assert cart.read(0x4000, 0) == 1
    for bank in range(banks):
        cart.write(0x2000 + bank * 0x40, bank, 0)
        assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0, bank)  # 0 stays 0
    cart.write(0x3FFF, 0x80 | 5, 0)
    assert cart.read(0x4000, 0) == 5
    cart.write(0x6000, 1, 0)  # nothing there
    assert cart.read(0x4000, 0) == 5


@pytest.mark.parametrize("make", [huc1, huc3])
def test_ram_banks(make):
    cart = make()
    cart.write(0x0000, 0x0A, 0)
    for bank in range(4):
        cart.write(0x4000, bank, 0)
        cart.write(0xA123, 0x50 + bank, 0)
    for bank in range(4):
        cart.write(0x5FFF, bank | 0xF0, 0)
        assert cart.read(0xA123, 0) == cart.ram[bank * 0x2000 + 0x123] == 0x50 + bank
    assert cart.read(0xC000, 0) is None


# -- HuC1 ----------------------------------------------------------------------------


def test_huc1_ram_cannot_be_switched_off():
    cart = huc1()
    for select in (0x00, 0x0A, 0x0D, 0x0F, 0xFF):
        cart.write(0x0000, select, 0)
        cart.write(0xA000, select ^ 0x55, 0)
        assert cart.read(0xA000, 0) == select ^ 0x55


def test_huc1_infrared_register_replaces_the_ram():
    cart = huc1()
    cart.write(0xA000, 0x77, 0)
    cart.write(0xB000, 0x55, 0)
    before = bytes(cart.ram)
    cart.write(0x1FFF, 0x0E, 0)
    assert cart.read(0xA000, 0) == cart.read(0xBFFF, 0) == 0xC0
    cart.write(0xB000, 0x01, 0)
    assert cart.ram == before  # the write went to the transmitter alone
    assert cart.ir_led and cart.read(0xA000, 0) == 0xC0  # it does not see its own light
    cart.write(0xB000, 0x00, 0)
    assert not cart.ir_led
    cart.light = True
    assert cart.read(0xA000, 0) == 0xC1
    cart.write(0x0000, 0x00, 0)
    assert cart.read(0xA000, 0) == 0x77 and cart.read(0xB000, 0) == 0x55


def test_huc1_saves_its_ram_alone():
    cart = huc1()
    cart.write(0xBFFF, 0x12, 0)
    data = cart.save_ram()
    assert data == bytes(0x1FFF) + b"\x12" + bytes(0x6000)


# -- HuC3 ----------------------------------------------------------------------------


def command(cart: HuC3, value: int, t: int | None = None) -> int:
    """The games' sequence (Pan Docs HuC3.md) at ``t``, or in no time at all; returns the four
    response bits."""
    t = cart.now if t is None else t
    cart.write(0x0000, 0x0D, t)
    assert cart.read(0xA000, t) & 1
    cart.write(0x0000, 0x0B, t)
    cart.write(0xA000, value, t)
    cart.write(0x0000, 0x0D, t)
    cart.write(0xA000, 0xFE, t)
    assert cart.read(0xA000, t) & 1
    cart.write(0x0000, 0x0C, t)
    return cart.read(0xA000, t) & 0x0F


def seek(cart: HuC3, index: int) -> None:
    command(cart, 0x40 | index & 0x0F)
    command(cart, 0x50 | index >> 4)


def put(cart: HuC3, index: int, nybbles: list[int]) -> None:
    seek(cart, index)
    for n in nybbles:
        command(cart, 0x30 | n)


def get(cart: HuC3, index: int, count: int) -> list[int]:
    seek(cart, index)
    return [command(cart, 0x10) for _ in range(count)]


def nybbles(minutes: int, days: int) -> list[int]:
    return [n >> s & 0x0F for n in (minutes, days) for s in (0, 4, 8)]


def set_clock(cart: HuC3, minutes: int, days: int) -> None:
    put(cart, 0x00, [*nybbles(minutes, days), 1, 0])
    command(cart, 0x61)


def clock(cart: HuC3, t: int) -> list[int]:
    command(cart, 0x60, t)
    return get(cart, 0x00, 6)


def test_huc3_ram_is_read_only_in_mode_0_and_gone_in_the_others():
    cart = huc3()
    cart.write(0x0000, 0xFA, 0)  # the high four bits do not count
    cart.write(0xA000, 0x21, 0)
    cart.write(0x0000, 0x00, 0)
    cart.write(0xA000, 0x99, 0)
    assert cart.read(0xA000, 0) == 0x21
    for mode in (*range(1, 10), 0x0F):
        cart.write(0x0000, mode, 0)
        cart.write(0xA000, 0x99, 0)
        assert cart.read(0xA000, 0) == 0xFF
    for mode in range(0x0B, 0x0F):
        cart.write(0x0000, mode, 0)
        cart.write(0xA000, 0x99, 0)
    assert cart.ram[0] == 0x21


def test_huc3_registers_share_bits():
    """What each register shows after $62 (forum thread 744; $E1 in $C was read off a cartridge)."""
    cart = huc3()
    assert command(cart, 0x62) == 1
    seen = {}
    for mode in (0x0B, 0x0C, 0x0D, 0x0E):
        cart.write(0x0000, mode, 0)
        seen[mode] = cart.read(0xBFFF, 0)
    assert seen == {0x0B: 0xE2, 0x0C: 0xE1, 0x0D: 0xE3, 0x0E: 0xE0}
    cart.light = True
    assert cart.read(0xA000, 0) == 0xE1
    cart.write(0xA000, 1, 0)
    assert cart.ir_led
    cart.write(0x0000, 0x0C, 0)
    cart.write(0xA000, 0x00, 0)  # $C takes no write
    assert cart.read(0xA000, 0) == 0xE1
    cart.write(0x0000, 0x0B, 0)
    cart.write(0xA000, 0x9C, 0)
    assert cart.read(0xA000, 0) == 0x9C
    cart.write(0x0000, 0x0D, 0)
    assert cart.read(0xA000, 0) == 0x9F


def test_huc3_a_command_waits_for_the_semaphore():
    cart = huc3()
    put(cart, 0x20, [7])
    seek(cart, 0x20)
    cart.write(0x0000, 0x0B, 0)
    cart.write(0xA000, 0x10, 0)
    cart.write(0x0000, 0x0D, 0)
    cart.write(0xA000, 0xFF, 0)  # bit 0 set: no request
    assert (cart.index, cart.response) == (0x20, 0)
    cart.write(0xA000, 0xFE, 0)
    assert (cart.index, cart.response) == (0x21, 7)


def test_huc3_reads_and_writes_its_memory():
    cart = huc3()
    put(cart, 0x3E, [1, 2, 3])
    assert get(cart, 0x3E, 3) == [1, 2, 3]
    seek(cart, 0x40)
    assert command(cart, 0x25) == 3  # a write leaves the response; no increment
    assert command(cart, 0x00) == 5 and command(cart, 0x00) == 5
    command(cart, 0x70)
    assert cart.index == 0x40
    put(cart, 0xFF, [9])
    assert cart.index == 0x00 and get(cart, 0xFF, 1) == [9]
    command(cart, 0x53)
    command(cart, 0x42)  # each half of the address keeps the other
    assert cart.index == 0x32
    command(cart, 0x51)
    assert cart.index == 0x12


def test_huc3_nybbles_08_to_1f_are_read_only_and_07_has_one_bit():
    cart = huc3()
    before = bytes(cart.memory)
    put(cart, 0x07, [0xF] * 26)
    assert cart.memory[0x07] == 1 and cart.memory[0x20] == 0xF
    assert cart.memory[0x08:0x20] == before[0x08:0x20]
    assert get(cart, 0x08, 2) == [0, 1] and get(cart, 0x1E, 2) == [0xE, 1]


def test_huc3_clock_counts_the_boards_cycles():
    cart = huc3()
    assert MINUTE_T == 251_658_240
    assert clock(cart, MINUTE_T - 1) == [0] * 6
    assert clock(cart, MINUTE_T) == [1, 0, 0, 0, 0, 0]
    set_clock(cart, 1439, 0xFFE)
    now = cart.now
    assert clock(cart, now + MINUTE_T - 1) == nybbles(1439, 0xFFE)
    assert clock(cart, now + MINUTE_T) == nybbles(0, 0xFFF)
    assert clock(cart, now + 1441 * MINUTE_T) == nybbles(0, 0)  # 4,096 days, then 0
    assert clock(cart, now + (1441 + 1500) * MINUTE_T) == nybbles(60, 1)


def test_huc3_clock_is_copied_only_when_asked():
    cart = huc3()
    clock(cart, 0)
    put(cart, 0x06, [5])
    cart.tick_to(3 * MINUTE_T)
    assert get(cart, 0x00, 1) == [0]
    assert clock(cart, 3 * MINUTE_T) == [3, 0, 0, 0, 0, 0]
    assert get(cart, 0x06, 1) == [5]


@pytest.mark.parametrize("flags, taken", [([1, 0], True), ([0, 0], False), ([1, 1], False)])
def test_huc3_setting_the_clock_asks_for_06_and_07(flags, taken):
    cart = huc3()
    put(cart, 0x00, [*nybbles(600, 3), *flags])
    command(cart, 0x61)
    assert (cart._clock_minutes() == 3 * 1440 + 600) is taken
    assert cart.memory[0x06] == (0 if taken else flags[0])


def test_huc3_setting_the_clock_moves_the_event_with_it():
    cart = huc3()
    set_clock(cart, 100, 2)
    put(cart, 0x58, nybbles(1430, 2))
    set_clock(cart, 120, 2)
    assert get(cart, 0x58, 6) == nybbles(10, 3)
    set_clock(cart, 100, 0)  # back by two days and twenty minutes
    assert get(cart, 0x58, 6) == nybbles(1430, 0)
    set_clock(cart, 100, 0xFFF)  # past the end of the range: it wraps
    set_clock(cart, 200, 0xFFF)
    assert get(cart, 0x58, 6) == nybbles((1430 + 100) % 1440, 0)


def test_huc3_stand_in_the_end_of_list_bit_is_not_part_of_the_event():
    cart = huc3()
    put(cart, 0x58, nybbles(0x800, 0))
    set_clock(cart, 5, 0)
    assert get(cart, 0x58, 6) == nybbles(0x805, 0)


def test_huc3_tone_takes_two_commands_and_27():
    cart = huc3()
    command(cart, 0x6E)
    command(cart, 0x6E)
    assert cart.tones == 0  # $27 is 0
    put(cart, 0x26, [2, 1])
    put(cart, 0x00, [3, 4])
    command(cart, 0x6E)
    assert cart.tones == 0
    command(cart, 0x6E)
    assert (cart.tones, cart.tone) == (1, (2, 1))
    assert get(cart, 0x00, 2) == [0, 0]
    command(cart, 0x6E)
    command(cart, 0x62)
    command(cart, 0x6E)
    assert cart.tones == 1  # stand-in: the pair was broken


def test_huc3_save_keeps_the_ram_the_clock_and_the_running_minute():
    cart = huc3()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0xA000, 0x5A, 0)
    set_clock(cart, 77, 5)
    put(cart, 0x28, [1, 2, 3])
    cart.tick_to(10 * MINUTE_T + 1234)
    data = cart.save_ram()
    assert data is not None and len(data) == 0x8000 + HUC3_TRAILER
    other = huc3()
    other.load_ram(data)
    assert other.read(0xA000, 0) == 0x5A
    assert other.memory == cart.memory and other.save_ram() == data
    assert clock(other, MINUTE_T - 1235) == nybbles(87, 5)  # stand-in: no time passed while off
    assert clock(other, MINUTE_T - 1234) == nybbles(88, 5)


def test_huc3_takes_a_save_of_bare_ram():
    cart = huc3()
    for trailer in (b"", b"\x22" * 17, b"\x22" * HUC3_TRAILER):  # or another emulator's trailer
        assert cart.load_ram(b"\x11" * 0x8000 + trailer) == (not trailer)
        assert cart.ram == b"\x11" * 0x8000
        assert (cart.memory, cart.phase) == (huc3().memory, 0)


def test_huc3_knows_its_own_save_file():
    cart = huc3()
    data = cart.save_ram()
    assert cart.load_ram(data)
    for other in (data[1:], data + b"\0", data[:-1], data[:0x2000]):
        assert not cart.load_ram(other)


def test_huc3_clock_goes_on_over_a_new_power_on():
    cart = huc3()
    cart.tick_to(2 * MINUTE_T + 10)
    assert clock(cart, MINUTE_T - 11)[0] == 2
    assert clock(cart, MINUTE_T - 10)[0] == 3
    assert cart._clock_minutes() < CLOCK_RANGE


def test_huc3_moved_to_a_second_board():
    """The host brings the clock up to the old board's time first; without that the time since the
    last command is lost, a limit docs/cartridge.md states."""
    for told, minutes in ((True, 5), (False, 2)):
        cart = huc3()
        cart.tick_to(0)
        old = GameBoy(cart)
        old.t = 3 * MINUTE_T  # three minutes in which the game gives no command
        if told:
            cart.tick_to(old.t)
        new = GameBoy(cart)
        assert new.t < MINUTE_T
        cart.tick_to(2 * MINUTE_T)
        assert cart._clock_minutes() == minutes


# -- states --------------------------------------------------------------------------


def busy_huc1() -> HuC1:
    cart = huc1()
    for address, value in ((0x4000, 2), (0xA000, 9), (0x2000, 7), (0x0000, 0x0E), (0xA000, 1)):
        cart.write(address, value, 0)
    cart.light = True
    return cart


def busy_huc3() -> HuC3:
    cart = huc3()
    cart.write(0x4000, 3, 0)
    cart.write(0x2000, 9, 0)
    cart.write(0x0000, 0x0A, 0)
    cart.write(0xA000, 8, 0)
    cart.write(0x0000, 0x0E, 0)
    cart.write(0xA000, 1, 0)
    cart.light = True
    put(cart, 0x26, [3, 1])
    command(cart, 0x6E)
    command(cart, 0x6E)
    set_clock(cart, 9, 9)
    command(cart, 0x62)
    command(cart, 0x6E, 3 * MINUTE_T + 5)
    return cart


@pytest.mark.parametrize("busy, new", [(busy_huc1, huc1), (busy_huc3, huc3)])
def test_a_state_carries_every_field(busy, new):
    cart, other, fresh = busy(), new(), new()
    fixed = {"header", "rom", "rom_mask"}
    same = [n for n in vars(cart) if n not in fixed and vars(cart)[n] == vars(fresh)[n]]
    assert same == []  # every field differs from power-on, so a field left out would show
    other.load_state(cart.save_state())
    assert vars(other) == vars(cart)
    with pytest.raises(ValueError):
        other.load_state(cart.save_state()[:-1])


def test_a_copied_board_goes_on_the_same():
    """The board has no state file; a copy of the whole of it carries the chip and its clock."""
    rom = image(0xFE)
    # loop: select $D, run the command in $B again and again; the program reads its answers
    program = "3E0BEA0000 3E60EA00A0 3E0DEA0000 3EFEEA00A0 FA00A0 18E5"
    code = bytes.fromhex(program.replace(" ", ""))
    rom[0x100:0x103] = bytes.fromhex("C35001")
    rom[0x150 : 0x150 + len(code)] = code
    gb = GameBoy(load_cartridge(bytes(rom)))
    gb.cartridge.phase = MINUTE_T - 70224  # the minute ends one frame on
    gb.run_frames(1)
    twin = copy.deepcopy(gb)
    for board in (gb, twin):
        board.run_frames(3)
    assert gb.cartridge._clock_minutes() == 1
    assert gb.cartridge.save_state() == twin.cartridge.save_state()
    assert (gb.t, gb.cpu.pc) == (twin.t, twin.cpu.pc)


# -- Mani 4 in 1 -----------------------------------------------------------------------


def mani(first: int = 0x01, menu: int = 0x11) -> bytearray:
    rom = image(first, banks=32, ram=0)
    put_header(rom, len(rom) - 0x8000, menu)
    return rom


def test_mani_menu_of_type_11_is_an_mmm01():
    cart = load_cartridge(bytes(mani()))
    assert isinstance(cart, MMM01) and cart.header.board == "mmm01"
    assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (30, 31)  # the menu


def pair(cart: MMM01) -> tuple[int | None, int | None]:
    return cart.read(0x0000, 0), cart.read(0x4000, 0)


@pytest.mark.parametrize("game", range(4))
def test_an_mmm01_maps_the_chosen_game(game):
    """A Mani menu's own four writes, for 128 KiB games: the third game is $68, $30, $70, $40."""
    cart = load_cartridge(bytes(mani()))
    first = game * 8
    for address, value in ((0x2000, 0x60 | first), (0x6000, 0x30), (0x4000, 0x70)):
        cart.write(address, value, 0)
        assert pair(cart) == (30, 31)  # the menu until the last write
    cart.write(0x0000, 0x40, 0)
    assert pair(cart) == (first, first + 1)
    for bank in range(32):
        cart.write(0x2000, bank, 0)  # the game cannot leave its 128 KiB
        assert pair(cart) == (first, first + (bank % 8 or 1))
    cart.write(0x6000, 0x3E, 0)  # nor change the mask any more
    cart.write(0x2000, 0x1F, 0)
    assert pair(cart) == (first, first + 7)


@pytest.mark.parametrize("mask, kept", [(0x00, 0), (0x20, 0x10), (0x3C, 0x1E), (0x3E, 0x1E)])
def test_mmm01_rom_mask_sits_in_bits_1_to_5(mask, kept):
    cart = load_cartridge(bytes(mani()))
    cart.write(0x2000, 0x1F, 0)
    cart.write(0x6000, mask, 0)
    cart.write(0x0000, 0x40, 0)
    assert pair(cart) == (kept, 31)


def mmm01_with_ram() -> MMM01:
    rom = image(0x01, banks=512, ram=0)
    put_header(rom, len(rom) - 0x8000, 0x0D, 4)
    return load_cartridge(bytes(rom))


def test_mmm01_ram_banks_under_a_mask():
    cart = mmm01_with_ram()
    cart.ram[:] = bytes(bank for bank in range(16) for _ in range(0x2000))
    cart.write(0x4000, 0x0E, 0)  # RAM high 3, low 2
    cart.write(0x0000, 0x2A, 0)  # bit 1 of the low part is the game's
    cart.write(0x0000, 0x6A, 0)
    cart.write(0x4000, 0x01, 0)
    assert cart.read(0xA000, 0) == 14  # mode 0: the game's bank 0
    cart.write(0x6000, 1, 0)
    assert cart.read(0xA000, 0) == 15
    cart.write(0x4000, 0x00, 0)
    assert cart.read(0xA000, 0) == 14


def test_mmm01_multiplex_trades_the_ram_bank_for_rom():
    cart = mmm01_with_ram()
    cart.ram[:] = bytes(bank for bank in range(16) for _ in range(0x2000))
    cart.write(0x2000, 0x60, 0)  # ROM mid 3
    cart.write(0x6000, 0x40, 0)
    cart.write(0x4000, 0x12, 0)  # ROM high 1, RAM low 2
    cart.write(0x0000, 0x2A, 0)
    cart.write(0x0000, 0x6A, 0)
    cart.write(0x4000, 0x01, 0)
    cart.write(0x2000, 0x05, 0)
    assert pair(cart) == (0xC0, 0xE5)  # 1:10:00000 and 1:11:00101
    cart.write(0x6000, 1, 0)
    assert pair(cart) == (0xE0, 0xE5)
    assert cart.read(0xA000, 0) == 3


def test_type_11_in_the_last_bank_is_an_mmm01_only_beside_an_mbc1():
    assert type(load_cartridge(bytes(mani(first=0x11)))) is MBC3
    assert type(load_cartridge(bytes(mani(menu=0x13)))) is MBC1
    rom = mani()
    rom[-0x8000 + 0x14D] ^= 1  # a header that is not whole
    assert type(load_cartridge(bytes(rom))) is MBC1


# -- the command line and the window's console -------------------------------------------


def test_the_command_line_reads_a_zip(tmp_path, capsys):
    packed = tmp_path / "game.zip"
    with zipfile.ZipFile(packed, "w") as z:
        z.writestr("readme.txt", "not this")
        z.writestr("game.gb", bytes(image(0xFF, banks=2)))
    assert main([str(packed), "--frames", "1"]) == 0
    assert "huc1" in capsys.readouterr().err


def test_the_command_line_refuses_a_zip_without_an_image(tmp_path, capsys):
    empty, broken = tmp_path / "empty.zip", tmp_path / "broken.zip"
    with zipfile.ZipFile(empty, "w"):
        pass
    broken.write_bytes(b"not a zip")
    for path in (empty, broken):
        with pytest.raises(SystemExit):
            main([str(path)])
        assert "no image in" in capsys.readouterr().err


def test_the_console_saves_the_clock_up_to_now(tmp_path):
    path = tmp_path / "game.gb"
    path.write_bytes(bytes(image(0xFE)))
    console = Console(path, "dmg", "skip")
    console.cartridge.phase = MINUTE_T - 70224
    console.run_frame()
    console.run_frame()
    console.save()
    again = Console(path, "dmg", "skip").cartridge
    assert again._clock_minutes() == 1 and 0 < again.phase < 2 * 70224
