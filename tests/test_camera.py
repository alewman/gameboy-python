# SPDX-License-Identifier: MIT
"""The Game Boy Camera's cartridge, on images and light made here.

The answers come from documents (cartridge/camera.py names them), not from a test program and not
from a cartridge: these tests hold the code to them and show nothing about the hardware by
themselves. A test named ``assumed`` holds a choice of this board that no source gives, or one
fitted to what the game does. The expected numbers are worked out here from the documents' own
figures (volts, decibels, clocks), not taken from the code.
"""

from __future__ import annotations

import copy
import zlib

import pytest

from gameboy_python import MACHINES, GameBoy, load_cartridge
from gameboy_python.cartridge import PocketCamera
from gameboy_python.cartridge.camera import built_in_picture
from gameboy_python.cartridge.header import NINTENDO_LOGO_START as LOGO

M = 4  # T-cycles in an M-cycle, one cycle of PHI at normal speed
#: M-cycles of a capture without its exposure: one clock of reset, eight registers of 11 bits, one
#: of START, then 128 x 128 pixels (data sheet p. 16-17), two M-cycles a clock (Pan Docs)
FIXED = 2 * (1 + 8 * 11 + 1 + 128 * 128)

A000, GAIN, EXPOSURE_HIGH, EXPOSURE_LOW, LEVEL, OFFSET, MATRIX = 0, 1, 2, 3, 4, 5, 6
HORIZONTAL, VERTICAL, BOTH = 0x20, 0x40, 0x60  # VH, in A001
N = 0x80
EXTRACT, INVERT = 0x80, 0x08  # E3 and I, in A004
POSITIVE = 0b011  # to A000: start, with the positive picture's 1-D filter


def image(banks: int = 64) -> bytes:
    """A ROM whose every bank starts with its own number, with a good header."""
    rom = bytearray(banks * 0x4000)
    for bank in range(banks):
        rom[bank * 0x4000] = bank
    rom[0x104:0x114] = LOGO
    rom[0x147] = 0xFC
    rom[0x149] = 0x04
    rom[0x14D] = -sum(rom[0x134:0x14D]) - 0x19 & 0xFF
    return bytes(rom)


def camera() -> PocketCamera:
    cart = load_cartridge(image())
    assert isinstance(cart, PocketCamera)
    return cart


def poke(cart: PocketCamera, register: int, *values: int, t: int = 0) -> None:
    """Write registers from ``register`` on, and leave the registers selected."""
    cart.write(0x4000, 0x10, t)
    for i, value in enumerate(values):
        cart.write(0xA000 + register + i, value, t)


def peek(cart: PocketCamera, bank: int, address: int, t: int = 0) -> int:
    cart.write(0x4000, bank, t)
    return cart.read(address, t)


def busy(cart: PocketCamera, t: int) -> int:
    return peek(cart, 0x10, 0xA000, t) & 1


def setup(cart, gain=0, steps=0x800, level=0, offset=0x20, matrix=(0x40, 0x80, 0xC0), t=0):
    """Vref 0 V and an offset of +0 V unless told otherwise; the same three limits in all 16
    places when ``matrix`` has three."""
    limits = bytes(matrix) if len(matrix) == 48 else bytes(matrix) * 16
    poke(cart, GAIN, gain, steps >> 8, steps & 0xFF, level, offset, *limits, t=t)


def length(steps: int) -> int:
    return (FIXED + 16 * steps) * M


def shoot(cart, trigger=POSITIVE, t=0, steps=0x800) -> int:
    """One whole capture; returns the time it is over."""
    poke(cart, A000, trigger, t=t)
    end = t + length(steps)
    cart.tick_to(end)
    assert not busy(cart, end)
    return end


def shades(cart, rows=range(8, 120), t=1 << 40) -> list[list[int]]:
    """The picture in RAM bank 0 by sensor row, unpacked as the Game Boy's tiles, 16 across."""
    cart.write(0x4000, 0, t)
    ram = bytes(cart.read(0xA000 + i, t) for i in range(0x1000))
    out = []
    for y in rows:
        line = []
        for x in range(128):
            at = (y // 8 * 16 + x // 8) * 16 + y % 8 * 2
            bit = 7 - x % 8
            line.append((ram[at] >> bit & 1) | (ram[at + 1] >> bit & 1) << 1)
        out.append(line)
    return out


def flat(cart, light: int, **settings) -> set[int]:
    """The shades of an evenly lit picture."""
    cart.light = bytes([light]) * 16384
    setup(cart, **settings)
    shoot(cart, steps=settings.get("steps", 0x800))
    return {shade for row in shades(cart) for shade in row}


def level(cart, light: int, trigger=POSITIVE, at=(64, 64), scene=None, **settings) -> int:
    """The controller's 8-bit reading of one pixel, found by halving with the matrix: a limit
    above it darkens the pixel."""
    cart.light = scene or bytes([light]) * 16384
    low, high = 0, 256
    while high - low > 1:
        middle = (low + high) // 2
        setup(cart, matrix=(middle, middle, middle), **settings)
        shoot(cart, trigger, steps=settings.get("steps", 0x800))
        if shades(cart, range(at[1], at[1] + 1))[0][at[0]]:
            high = middle
        else:
            low = middle
    return low


#: assumed: the volts that read as 256 (FITTED), and the volts one unit of light gives a pixel in
#: one step of exposure, so that full light fills the output's 2 V at 14 dB in $0800 steps
FULL_SCALE = 3.15
UNIT = 2.0 / (255 * 0x800 * 10 ** (14 / 20))


def reading(volts: float) -> float:
    return min(255, max(0, volts / FULL_SCALE * 256))


def near(got: int, volts: float) -> bool:
    return abs(got - (reading(volts) - 0.5)) <= 1.5


# -- banks ---------------------------------------------------------------------------


def test_rom_banks():
    cart = camera()
    assert cart.read(0x4000, 0) == 1
    for bank in range(64):
        cart.write(0x2000 + bank * 0x40, bank, 0)
        assert (cart.read(0x0000, 0), cart.read(0x4000, 0)) == (0, bank)
    cart.write(0x3FFF, 0xC5, 0)  # assumed: the top two bits are not there
    assert cart.read(0x4000, 0) == 5
    cart.write(0x6000, 9, 0)
    assert cart.read(0x4000, 0) == 5
    assert cart.read(0xC000, 0) is None


def test_ram_banks():
    cart = camera()
    assert len(cart.save_ram()) == 0x20000
    cart.write(0x1FFF, 0x0A, 0)
    for bank in range(16):
        cart.write(0x5FFF, bank, 0)
        cart.write(0xA000, 0x30 + bank, 0)
        cart.write(0xBFFF, 0x50 + bank, 0)
    for bank in range(16):
        assert (peek(cart, bank, 0xA000), peek(cart, bank, 0xBFFF)) == (0x30 + bank, 0x50 + bank)
        assert cart.save_ram()[bank * 0x2000] == 0x30 + bank


def test_ram_is_locked_for_writing_only():
    cart = camera()
    cart.write(0xA123, 1, 0)
    assert cart.read(0xA123, 0) == 0  # locked at power-on, and bank 0
    cart.write(0x0000, 0x0A, 0)
    cart.write(0xA123, 2, 0)
    cart.write(0x0000, 0x00, 0)
    cart.write(0xA123, 3, 0)
    assert cart.read(0xA123, 0) == 2  # reading needs no key
    cart.write(0x0000, 0x0B, 0)  # assumed: only $0A opens it
    cart.write(0xA123, 4, 0)
    assert cart.read(0xA123, 0) == 2


def test_assumed_only_0a_opens_the_ram():
    """Not even another value whose low four bits are $A; and any of them shuts it again."""
    cart = camera()
    for value in range(0x100):
        cart.write(0x0000, 0x0A, 0)
        cart.write(0xA000, 1, 0)
        cart.write(0x0000, value, 0)
        cart.write(0xA000, 2, 0)
        assert cart.read(0xA000, 0) == (2 if value == 0x0A else 1), hex(value)


# -- registers -----------------------------------------------------------------------


def test_only_a000_reads_back_and_only_its_low_three_bits():
    cart = camera()
    cart.write(0x4000, 0x10, 0)
    assert {cart.read(0xA000 + i, 0) for i in range(0x2000)} == {0}
    for i in range(1, 0x80):
        cart.write(0xA000 + i, 0xFF, 0)
    assert {cart.read(0xA000 + i, 0) for i in range(0x2000)} == {0}
    cart.write(0xA000, 0xFE, 0)
    assert cart.read(0xA000, 0) == 0x06
    cart.write(0xA000, 0xFF, 0)
    assert cart.read(0xA000, 0) == 0x07
    assert cart.ram == bytes(0x20000)


def test_bit_4_selects_the_registers_whatever_the_others_are():
    cart = camera()
    poke(cart, A000, 0x04)
    for bank in range(0x100):
        assert peek(cart, bank, 0xA000) == (0x04 if bank & 0x10 else 0)


def test_the_registers_repeat_every_128_bytes_and_need_no_key():
    cart = camera()
    cart.write(0x4000, 0x10, 0)
    cart.write(0xBF80, 0x02, 0)
    assert [cart.read(0xA000 + i * 0x80, 0) for i in range(64)] == [0x02] * 64
    cart.write(0xB385, 0x3F, 0)  # A005: an offset of about a volt
    cart.write(0xA006, 0x01, 0)
    cart.write(0xA081, 0x00, 0)
    cart.light = bytes(16384)
    cart.write(0xA002, 0, 0)
    shoot(cart, steps=0)
    assert set(shades(cart)[0]) == {0}  # a volt is above every limit but none is above 1


# -- a capture's time ----------------------------------------------------------------


@pytest.mark.parametrize("steps", [0, 1, 0x30, 0x100, 0x1234, 0xFFFF])
def test_a_capture_takes_the_setup_the_exposure_and_the_reading(steps):
    """A step of exposure is 16 PHI clocks (Pan Docs), the rest the data sheet's clocks."""
    cart = camera()
    setup(cart, steps=steps)
    start = 1000
    poke(cart, A000, 1, t=start)
    end = start + length(steps)
    assert busy(cart, start) and busy(cart, end - 1)
    assert not busy(cart, end) and not busy(cart, end + 100)


def test_ram_is_shut_during_a_capture():
    cart = camera()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 3, 0)
    cart.write(0xA000, 0x77, 0)
    setup(cart, steps=0x10)
    poke(cart, A000, 1)
    during, after = length(0x10) - 1, length(0x10)
    assert peek(cart, 3, 0xA000, during) == 0
    cart.write(0xA000, 0x55, during)
    assert busy(cart, during) == 1
    assert peek(cart, 3, 0xA000, after) == 0x77


def test_a_write_with_bit_0_clear_stops_it_and_ram_opens():
    cart = camera()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 3, 0)
    cart.write(0xA000, 0x77, 0)
    setup(cart, steps=0x10)
    poke(cart, A000, 0x07)
    poke(cart, A000, 0x04, t=5000)
    assert peek(cart, 0x10, 0xA000, 5000) == 0x04
    assert peek(cart, 3, 0xA000, 5000) == 0x77
    cart.write(0xA000, 0x78, 5000)
    assert peek(cart, 3, 0xA000, 5000) == 0x78


def test_a_stopped_capture_goes_on_where_it_was():
    """With the exposure it had, and (assumed) with the clocks it still owed."""
    cart = camera()
    setup(cart, steps=0x100)
    poke(cart, A000, 1)
    stop, again = 8 * 1000, 10**6
    poke(cart, A000, 0, t=stop)
    assert not busy(cart, again)
    poke(cart, EXPOSURE_HIGH, 0xFF, 0xFF, t=again)
    poke(cart, A000, 1, t=again)
    end = again + length(0x100) - stop
    assert busy(cart, end - 1) and not busy(cart, end)
    poke(cart, A000, 1, t=end)  # that one is over: the next is new, with the new exposure
    assert busy(cart, end + length(0xFFFF) - 1) and not busy(cart, end + length(0xFFFF))


def test_a_stopped_capture_goes_on_with_the_old_settings():
    cart = camera()
    cart.light = bytes([255]) * 16384
    setup(cart, matrix=(1, 2, 3))
    poke(cart, A000, POSITIVE)
    poke(cart, A000, 0, t=100)
    setup(cart, gain=N | BOTH, level=EXTRACT, matrix=(0xFF, 0xFF, 0xFF), t=200)
    poke(cart, A000, 0b101, t=800)
    cart.tick_to(10**7)
    assert {s for row in shades(cart) for s in row} == {0}


def test_settings_written_during_a_capture_wait_for_the_next():
    cart = camera()
    cart.light = bytes([255]) * 16384
    setup(cart, matrix=(1, 2, 3))
    poke(cart, A000, POSITIVE)
    setup(cart, steps=0, matrix=(0xFF, 0xFF, 0xFF), t=100)
    assert busy(cart, length(0x800) - 1) and not busy(cart, length(0x800))
    assert {s for row in shades(cart) for s in row} == {0}
    shoot(cart, t=10**7, steps=0)
    assert {s for row in shades(cart) for s in row} == {3}


def test_assumed_a_second_start_changes_nothing_but_the_two_bits():
    cart = camera()
    setup(cart, steps=0x100)
    poke(cart, A000, POSITIVE)
    poke(cart, A000, 0b101, t=5003)  # in the middle of a clock
    assert peek(cart, 0x10, 0xA000, 5003) == 0b101
    assert busy(cart, length(0x100) - 1) and not busy(cart, length(0x100))


def test_phi_runs_twice_as_fast_at_double_speed():
    """The same clocks in half the time, so half the light too: Pan Docs asks for the double."""
    slow, fast = camera(), camera()
    fast.set_phi(2, 0)
    for cart in (slow, fast):
        cart.light = bytes([128]) * 16384
        setup(cart, steps=0x400, matrix=(1, 2, 3))
        poke(cart, A000, POSITIVE)
    assert busy(slow, length(0x400) - 1) and not busy(slow, length(0x400))
    assert busy(fast, length(0x400) // 2 - 1) and not busy(fast, length(0x400) // 2)
    assert level(fast, 128, steps=0x800) == level(slow, 128, steps=0x400)
    later = camera()  # assumed: a change in the middle of a capture counts from there on
    setup(later, steps=0x400)
    poke(later, A000, POSITIVE)
    later.set_phi(2, 8000)
    end = 8000 + (length(0x400) - 8000) // 2
    assert busy(later, end - 1) and not busy(later, end)


def test_the_board_tells_the_cartridge_its_speed():
    """A Color board at double speed: LD A,1; LDH ($4D),A; STOP, on a cartridge marked for it."""
    rom = bytearray(image())
    rom[0x143] = 0x80
    rom[0x100:0x103] = bytes.fromhex("C35001")
    rom[0x150:0x158] = bytes.fromhex("3E01E04D100018FE")
    gb = GameBoy(load_cartridge(bytes(rom)), MACHINES["cgb"])
    assert gb.cartridge.phi_t == 4
    gb.run_frames(3)
    assert gb.double_speed and gb.cartridge.phi_t == 2


# -- where the picture goes ----------------------------------------------------------


def test_the_picture_is_112_rows_of_tiles_from_a100():
    """Sensor rows 8 to 119, in the first RAM bank."""
    cart = camera()
    cart.ram[:] = b"\x5a" * 0x20000
    assert flat(cart, 0, matrix=(1, 1, 1)) == {3}
    assert cart.ram[0x100:0xF00] == b"\xff" * 0xE00
    assert set(cart.ram[0xF00:]) == {0x5A}  # the last eight rows are dropped


def test_assumed_the_first_eight_rows_land_at_a000():
    """OBSERVED: the game sets its black level by the bytes at $A002-$A008, which it never wrote."""
    cart = camera()
    cart.ram[:] = b"\x5a" * 0x20000
    flat(cart, 0, matrix=(1, 1, 1))
    assert cart.ram[:0x100] == b"\xff" * 0x100


def test_every_pixel_has_its_place():
    """One lit pixel at a time: x runs right from bit 7, y down, the first pixel top left."""
    for x, y in [(0, 8), (1, 8), (7, 9), (8, 8), (127, 8), (0, 15), (0, 16), (77, 50), (127, 119)]:
        cart = camera()
        light = bytearray(16384)
        light[y * 128 + x] = 255
        cart.light = bytes(light)
        setup(cart, matrix=(0x10, 0x10, 0x10))
        shoot(cart)
        rows = enumerate(shades(cart), 8)
        lit = [(c, r) for r, row in rows for c, shade in enumerate(row) if not shade]
        assert lit == [(x, y)]


def test_pixels_reach_ram_as_they_are_read():
    """A capture stopped half way leaves the old picture below; then it is finished."""
    cart = camera()
    flat(cart, 0, matrix=(1, 1, 1))
    cart.light = bytes([255]) * 16384
    setup(cart, steps=0x800, matrix=(1, 1, 1))
    start = 10**8
    poke(cart, A000, POSITIVE, t=start)
    read = 50 * 128 + 13  # pixels: 50 rows and 13
    at = start + 2 * M * (1 + 88 + 1 + 8 * 0x800 + read)
    poke(cart, A000, 0, t=at - 1)
    poke(cart, A000, 1, t=at - 1 + 100)
    poke(cart, A000, 0, t=at + 7 + 100)  # assumed: the clock begun when it stopped is lost
    rows = shades(cart, t=at + 200)
    assert rows[:42] == [[0] * 128] * 42
    assert rows[42] == [0] * 13 + [3] * 115
    assert rows[43:] == [[3] * 128] * 69
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 0, at + 300)
    cart.write(0xA100, 0xFF, at + 300)  # the game's own write over a pixel already read stays
    poke(cart, A000, 1, t=at + 1000)
    cart.tick_to(at + 10**7)
    assert shades(cart) == [[1] * 8 + [0] * 120] + [[0] * 128] * 111


# -- the dither matrix ---------------------------------------------------------------


def test_three_limits_make_four_shades():
    """Below all three is shade 3, the darkest; a reading equal to a limit is not below it
    (assumed)."""
    cart = camera()
    value = level(cart, 100)
    assert 0x20 < value < 0xE0
    assert flat(cart, 100, matrix=(value + 1, value + 2, value + 3)) == {3}
    assert flat(cart, 100, matrix=(value, value + 1, value + 2)) == {2}
    assert flat(cart, 100, matrix=(value - 1, value, value + 1)) == {1}
    assert flat(cart, 100, matrix=(value - 2, value - 1, value)) == {0}


def test_the_matrix_is_sorted_by_rows():
    """Place (x, y) of the 4 x 4 has its three bytes at $A006 + 3 * (4 * y + x)."""
    for place in range(16):
        cart = camera()
        limits = bytearray(48)
        limits[3 * place : 3 * place + 3] = b"\xff\xff\xff"
        cart.light = bytes([100]) * 16384
        setup(cart, matrix=limits)
        shoot(cart)
        rows = shades(cart)
        lit = {(x % 4, y % 4) for y, row in enumerate(rows) for x, s in enumerate(row) if s}
        assert lit == {(place % 4, place // 4)}
        assert sum(1 for row in rows for s in row if s) == 128 * 112 // 16


# -- the sensor: exposure, gain, level -----------------------------------------------


def test_light_times_exposure():
    cart = camera()
    assert level(cart, 200, steps=0) == 0
    for light, steps in [(100, 0x800), (200, 0x400), (50, 0x1000), (255, 0x800), (255, 0x100)]:
        got = level(cart, light, steps=steps)
        assert near(got, light * steps * UNIT * 10 ** (14 / 20)), (light, steps, got)


GAINS = [14, 15.5, 17, 18.5, 20, 21.5, 23, 24.5, 26, 29, 32, 35, 38, 41, 45.5, 51.5]


@pytest.mark.parametrize("code", range(32))
def test_gain(code):
    """The data sheet's 32 decibel figures (p. 13-14); bit 4 is worth 6 dB."""
    factor = 10 ** ((GAINS[code & 15] + (6 if code & 16 else 0)) / 20)
    steps = 0x800 if code & 15 < 10 else 0x100
    light = max(1, round(1.0 / (steps * UNIT * factor)))
    got = level(camera(), light, gain=code, steps=steps)
    assert near(got, light * steps * UNIT * factor), got


@pytest.mark.parametrize("vref", range(8))
def test_the_output_voltage(vref):
    """Half a volt a step (p. 13)."""
    assert near(level(camera(), 0, level=vref, steps=0), 0.5 * vref)


@pytest.mark.parametrize("offset, volts", [(0x20, 0), (0x21, 0.032), (0x3F, 0.992), (0x30, 0.512),
                                           (0x00, 0), (0x1F, -0.992), (0x10, -0.512)])  # fmt: skip
def test_the_offset(offset, volts):
    """32 mV a step, up with bit 5 and down without (p. 12-13)."""
    assert near(level(camera(), 0, level=3, offset=offset, steps=0), 1.5 + volts)


@pytest.mark.parametrize("z", [0x40, 0x80, 0xC0])
def test_assumed_the_zero_calibration_has_nothing_to_correct(z):
    cart = camera()
    assert level(cart, 90, level=3, offset=0x25 | z) == level(cart, 90, level=3, offset=0x25)


def test_the_output_swings_two_volts():
    """Full light stops at 2 V over the dark level (p. 3), however much more there is."""
    cart = camera()
    assert near(level(cart, 255, steps=0xFFFF, gain=0x08), 2.0)
    assert near(level(cart, 255, steps=0xFFFF, gain=0x08, level=INVERT | 6), 1.0)


def test_inverted():
    cart = camera()
    swing = 100 * 0x800 * UNIT * 10 ** (14 / 20)
    assert near(level(cart, 100, level=4), 2.0 + swing)
    assert near(level(cart, 100, level=INVERT | 4), 2.0 - swing)
    assert level(cart, 100, level=INVERT) == 0  # nothing below 0 V


@pytest.mark.parametrize("mode", [0, VERTICAL, BOTH])
def test_inverted_with_n_set(mode):
    """N makes the chip ignore P and M, not I: "V Enh. Inv." and "2D Enh. Inv." (p. 14). Without an
    edge mode: assumed."""
    swing = 100 * 0x800 * UNIT * 10 ** (14 / 20)
    for trigger in (0b001, POSITIVE, 0b101):
        got = level(camera(), 100, trigger=trigger, gain=N | mode, level=INVERT | 4)
        assert near(got, 2.0 - swing)


def test_assumed_what_bits_1_and_2_of_a000_mean():
    """Bit 1 weighs the pixel +1 (register P), bit 2 -1 (M): the data sheet's positive picture is
    P 01, M 00 and its negative P 00, M 01 (p. 15); neither, or both, leave the dark level."""
    cart = camera()
    swing = 100 * 0x800 * UNIT * 10 ** (14 / 20)
    for trigger, sign in [(0b001, 0), (0b011, 1), (0b101, -1), (0b111, 0)]:
        assert near(level(cart, 100, trigger=trigger, level=4), 2.0 + sign * swing)
        # N makes the chip ignore P and M (p. 10)
        assert near(level(cart, 100, trigger=trigger, gain=N, level=4), 2.0 + swing)


def test_the_first_five_rows_are_dark():
    """128 x 123 pixels see (p. 3); the game's black level needs rows 1-4 dark (assumed: which)."""
    cart = camera()
    cart.light = bytes([255]) * 16384
    setup(cart, matrix=(1, 1, 1))
    shoot(cart)
    assert shades(cart, range(8)) == [[3] * 128] * 5 + [[0] * 128] * 3


# -- the sensor: edges ---------------------------------------------------------------

#: E2-E0 and the ratio they stand for (p. 11)
RATIOS = [0.5, 0.75, 1.0, 1.25, 2.0, 3.0, 4.0, 5.0]
CENTRE, NORTH, SOUTH, WEST, EAST = 60, 50, 45, 40, 52


def cross() -> bytes:
    """Five different pixels around (64, 64) on black."""
    light = bytearray(16384)
    for x, y, value in [(64, 64, CENTRE), (64, 63, NORTH), (64, 65, SOUTH), (63, 64, WEST),
                        (65, 64, EAST)]:  # fmt: skip
        light[y * 128 + x] = value
    return bytes(light)


EDGES = {
    HORIZONTAL: 2 * CENTRE - WEST - EAST,
    VERTICAL: 2 * CENTRE - NORTH - SOUTH,
    BOTH: 4 * CENTRE - NORTH - SOUTH - WEST - EAST,
}


@pytest.mark.parametrize("mode", EDGES)
@pytest.mark.parametrize("ratio", range(8))
@pytest.mark.parametrize("extract", [0, EXTRACT])
def test_edges(mode, ratio, extract):
    """The six formulas of p. 10: extraction gives the edge alone, enhancement adds the pixel."""
    signal = EDGES[mode] * RATIOS[ratio] + (0 if extract else CENTRE)
    steps = 0x200
    volts = 0.5 + signal * steps * UNIT * 10 ** (14 / 20)
    got = level(camera(), 0, scene=cross(), gain=N | mode, steps=steps,
                level=extract | ratio << 4 | 1)  # fmt: skip
    assert near(got, min(volts, 2.5)), got


def test_an_edge_may_be_negative():
    light = bytearray(16384)
    light[64 * 128 + 63] = 100
    volts = 2.0 - 100 * 0x800 * UNIT * 10 ** (14 / 20)
    got = level(camera(), 0, scene=bytes(light), gain=HORIZONTAL, level=EXTRACT | 2 << 4 | 4)
    assert near(got, volts)


def test_without_an_edge_mode_the_ratio_does_nothing():
    """VH 00 is no edge operation; E3 should then be low (p. 11), and assumed: is ignored."""
    cart = camera()
    plain = level(cart, 0, scene=cross())
    for e in (0x10, 0x70, EXTRACT, EXTRACT | 0x70):
        assert level(cart, 0, scene=cross(), level=e) == plain
        assert level(cart, 0, scene=cross(), level=e, gain=N) == plain


@pytest.mark.parametrize("at", [(0, 64), (127, 64), (64, 119)])
def test_even_light_has_no_edges_even_at_the_rim(at):
    """All 128 columns are effective (p. 10); assumed: the rim's missing neighbour equals it."""
    for mode in EDGES:
        assert near(level(camera(), 90, at=at, gain=N | mode, level=EXTRACT | 0x71), 0.5)


@pytest.mark.parametrize("mode", [VERTICAL, BOTH])
@pytest.mark.parametrize("above", [0, 255])
def test_assumed_a_dark_row_is_no_neighbour(mode, above):
    """Row 5, the first that sees, over even light: no edge, whatever falls on the dark rows."""
    scene = bytes([above]) * (5 * 128) + bytes([90]) * (123 * 128)
    got = level(camera(), 0, scene=scene, at=(64, 5), gain=N | mode, level=EXTRACT | 0x24)
    assert near(got, 2.0)


# -- the light -----------------------------------------------------------------------


def test_the_light_is_taken_as_any_16384_values():
    cart = camera()
    values = [(x * 7 + y * 3) % 256 for y in range(128) for x in range(128)]
    cart.light = values
    assert cart.light == bytes(values)
    for bad in (values[:-1], [*values, 0], [256, *values[1:]], [-1, *values[1:]]):
        with pytest.raises(ValueError):
            cart.light = bad
    assert cart.light == bytes(values)


def test_assumed_the_light_is_the_one_at_the_start():
    cart = camera()
    cart.light = bytes([255]) * 16384
    setup(cart, matrix=(1, 1, 1))
    poke(cart, A000, POSITIVE)
    cart.light = bytes(16384)
    cart.tick_to(length(0x800))
    assert shades(cart) == [[0] * 128] * 112


def test_the_built_in_picture_tells_every_side_apart():
    """The default light; the same each time, and unlike itself turned or mirrored."""
    light = built_in_picture()
    assert light == built_in_picture() == camera().light and len(light) == 16384
    assert zlib.crc32(light) == 0xB45AC168  # another tier must make the same one
    assert max(light) - min(light) > 128
    rows = [light[i : i + 128] for i in range(0, 16384, 128)]
    mirrored = b"".join(row[::-1] for row in rows)
    turned = b"".join(bytes(column) for column in zip(*rows, strict=True))
    for other in (mirrored, b"".join(rows[::-1]), light[::-1], turned):
        assert sum(abs(a - b) for a, b in zip(light, other, strict=True)) > 16384 * 8


# -- persistence ---------------------------------------------------------------------


def halfway() -> tuple[PocketCamera, int]:
    """Every register away from its power-on value, in the middle of reading a picture."""
    cart = camera()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x2000, 7, 0)
    cart.write(0x4000, 2, 0)
    cart.write(0xA000, 0x99, 0)
    cart.set_phi(2, 0)
    cart.light = [(x * y) % 251 for y in range(128) for x in range(128)]
    setup(cart, gain=N | BOTH | 1, steps=0x300, level=0x21, matrix=range(20, 68))
    poke(cart, A000, 0b111)
    t = length(0x300) // 2 - 5000 * M
    return cart, t


@pytest.mark.parametrize("stopped", [False, True])
def test_a_state_goes_on_where_it_was(stopped):
    cart, t = halfway()
    cart.tick_to(t)
    if stopped:
        poke(cart, A000, 0b110, t=t)
    other = camera()
    other.load_state(cart.save_state())
    assert other.save_state() == cart.save_state()
    assert vars(other) == vars(cart)
    end = length(0x300) // 2
    for c in (cart, other):
        assert c.read(0x4000, t) == 7
        if stopped:
            assert not busy(c, t)
            poke(c, A000, 1, t=t)
        assert busy(c, end - 1)
        assert not busy(c, end + 8)
        assert peek(c, 2, 0xA000, end + 8) == 0x99
        assert shades(c) == shades(cart)
    assert len({s for row in shades(cart) for s in row}) > 1
    before = other.save_state()
    for bad in (before[:-1], before + b"\0", b""):
        with pytest.raises(ValueError):
            other.load_state(bad)
    assert other.save_state() == before


def test_a_save_survives_a_restart():
    cart = camera()
    cart.write(0x0000, 0x0A, 0)
    cart.write(0x4000, 15, 0)
    cart.write(0xBFFF, 0x42, 0)
    after = camera()
    after.load_ram(cart.save_ram())
    assert peek(after, 15, 0xBFFF) == 0x42


def test_a_copy_of_the_board_carries_the_chip():
    cart, t = halfway()
    cart.tick_to(t)
    gb = GameBoy(cart)
    twin = copy.deepcopy(gb)
    assert twin.cartridge.save_state() == gb.cartridge.save_state()
    twin.cartridge.ram[0] ^= 1
    assert twin.cartridge.ram[0] != gb.cartridge.ram[0]
