# SPDX-License-Identifier: MIT
"""The Game Boy Camera's cartridge: the MAC-GBD controller and the M64282FP image sensor.

docs/cartridge.md "The Camera" has the derivation of the arithmetic and the clocks. Nothing here
was checked on a cartridge, and no test program checked on one is known, so nothing is TEST ROM.
The sources:

- DOC p. N: Mitsubishi's data sheet of the sensor, M64282FP ver. 1.1E (1998-05-21), page N of 18.
- DOC Pan Docs: the prose of its camera page alone. The page also holds program code; that was
  taken out by a script before the page was read here, and nothing here is from it.
- OBSERVED: what the game itself (Game Boy Camera, USA/Europe) writes to and reads from this
  cartridge. It shows what the game expects of the hardware, not what the hardware does.

What none of them says is marked FITTED, HYPOTHESIS or STAND-IN where it is decided.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from gameboy_python.cartridge.chipstate import FIELD, pack, unpack
from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

SIDE = 128  # pixels in a row, and rows (DOC p. 1)
PIXELS = SIDE * SIDE
#: DOC p. 3: 128 x 123 of them see. HYPOTHESIS: the other five rows are the first ones, and are
#: black. OBSERVED: the game sets its black level by rows 1-4
DARK_ROWS = 5
#: DOC Pan Docs: the controller leaves out the first eight and the last eight rows. OBSERVED
#: against it for the first eight: the game reads them back (class PocketCamera). So only the last
#: eight are left out here
KEPT = 120 * SIDE

# ----- the sensor's clocks: PHI / 2 (DOC Pan Docs) ----------------------------------------------

#: from the start to the exposure: a clock of reset, eight registers of 3 + 8 bits, a clock of START
#: (DOC p. 8, 16, 17). HYPOTHESIS: the controller does just this, and without a pause
SETUP_CLOCKS = 1 + 8 * (3 + 8) + 1
#: DOC: a step is 16 PHI clocks (Pan Docs), so 8 of the 500 kHz clock's 2 us: 16 us (p. 12)
STEP_CLOCKS = 8

# ----- the sensor's voltages, in whole nanovolts ------------------------------------------------

VOLT = 1_000_000_000
#: DOC p. 13-14: the gain in tenths of a decibel for G3-G0; G4 adds 6 dB
GAIN_DB10 = (140, 155, 170, 185, 200, 215, 230, 245, 260, 290, 320, 350, 380, 410, 455, 515)
#: the same as a factor, in thousandths: 10 ** (dB / 20)
GAINS = tuple(round(1000 * 10 ** ((db + g4) / 200)) for g4 in (0, 60) for db in GAIN_DB10)
#: DOC p. 11: the edge ratio for E2-E0, in quarters (50, 75, 100, 125, 200, 300, 400, 500 %)
RATIOS = (2, 3, 4, 5, 8, 12, 16, 20)
VREF_STEP = VOLT // 2  # DOC p. 13
OFFSET_STEP = 32_000_000  # DOC p. 12-13; 31 of them make the "1 V" of its table
SWING = 2 * VOLT  # DOC p. 3: the output's range, 2.0 V peak to peak
SUPPLY = 5 * VOLT  # DOC p. 3
#: STAND-IN: what one unit of light gives a pixel in a quarter step. Chosen so that full light (255)
#: just fills the swing at the lowest gain in $0800 steps, Pan Docs' exposure for a room with good
#: light by day: 2 V / (255 * $0800 * 4 * 5.012)
LIGHT_UNIT = 191
#: HYPOTHESIS: a pixel is full where it fills the swing at the lowest gain (Pan Docs: "There appears
#: to be some kind of limit")
FULL_PIXEL = SWING * 1000 // GAINS[0]

#: FITTED: the voltage that reads as 256 in the controller, whose converter no document describes.
#: OBSERVED: to find its black level the game tries Vref 2.5 V first for a limit of $D5, and 1.5 V
#: for $7F, $7E, $7D and $6A. Each is the nearest Vref there is only if this lies between 3.02 and
#: 3.30 V
FULL_SCALE = 3_150_000_000


def built_in_picture() -> bytes:
    """STAND-IN: the light on the sensor when nobody supplies any: a ramp from left to right, a
    bright disc at the upper left, dark bars at the lower right and a grey frame."""
    light = bytearray()
    for y in range(SIDE):
        for x in range(SIDE):
            if not (14 <= y < 114 and 6 <= x < 122):
                value = 110
            elif (x - 38) ** 2 + (y - 46) ** 2 < 20**2:
                value = 250
            elif x >= 74 and y >= 74 and x // 6 % 2:
                value = 12
            else:
                value = 40 + x
            light.append(value)
    return bytes(light)


def sense(light: Sequence[int], registers: Sequence[int], quarters: int) -> list[int]:
    """The sensor's output voltage for each pixel, in the order they are read.

    ``registers`` are A000-A005 as written; ``quarters`` is the exposure in quarter steps. DOC Pan
    Docs: edges first, then the gain, then the level.
    """
    trigger, mode, _, _, edge, offset = registers
    vertical, horizontal = mode & 0x40, mode & 0x20  # DOC p. 11: VH1 and VH0
    # DOC p. 11: E3 leaves the pixel itself out. HYPOTHESIS: E does nothing without an edge mode
    own = 0 if edge & 0x80 and (vertical or horizontal) else 4
    ratio = RATIOS[edge >> 4 & 7]
    gain = GAINS[mode & 0x1F]
    # DOC p. 10: N sets the chip's own P and M and ignores the ones sent; Pan Docs: these depend on
    # bits 1 and 2 of A000. HYPOTHESIS: bit 1 is P0 (+1) and bit 2 is M0 (-1), which gives the data
    # sheet's positive (P 01, M 00) and negative (P 00, M 01) settings (p. 15). OBSERVED: the game
    # sets bit 1 alone, for positive pictures. HYPOTHESIS: VH alone chooses the formula
    weight = 1 if mode & 0x80 else (trigger >> 1 & 1) - (trigger >> 2 & 1)
    # DOC p. 11: I inverts; p. 14: also with N set (its table's "V Enh. Inv." and others)
    if edge & 0x08:
        weight = -weight
    # DOC p. 12-13: Vref and the offset, whose bit 5 is the sign (set for plus). HYPOTHESIS: Z,
    # which sets the dark level right, finds nothing to correct here
    level = (edge & 7) * VREF_STEP
    level += (offset & 0x1F) * (OFFSET_STEP if offset & 0x20 else -OFFSET_STEP)

    unit = quarters * LIGHT_UNIT
    pixels = [min(value * unit, FULL_PIXEL) for value in light]
    out = [min(max(level, 0), SUPPLY)] * (DARK_ROWS * SIDE)
    for i in range(DARK_ROWS * SIDE, PIXELS):
        p = pixels[i]
        # DOC p. 10: twice the pixel less its two neighbours, for each direction that is on.
        # HYPOTHESIS: at the rim the missing neighbour is as bright as the pixel. The dark rows are
        # no neighbours, so the first row that sees is a rim too: DOC p. 10 counts two rows fewer
        # where a formula needs the rows above and below
        x = i % SIDE
        difference = 0
        if horizontal:
            west = pixels[i - 1] if x > 0 else p
            east = pixels[i + 1] if x < SIDE - 1 else p
            difference += 2 * p - west - east
        if vertical:
            north = pixels[i - SIDE] if i >= (DARK_ROWS + 1) * SIDE else p
            south = pixels[i + SIDE] if i < PIXELS - SIDE else p
            difference += 2 * p - north - south
        signal = (own * p + ratio * difference) // 4 * gain // 1000
        # HYPOTHESIS: the swing is the signal's, on either side of the dark level, and the supply's
        # two ends are the output's
        signal = weight * min(max(signal, -SWING), SWING)
        out.append(min(max(level + signal, 0), SUPPLY))
    return out


def dither(volts: Sequence[int], matrix: Sequence[int]) -> bytes:
    """The controller's part: a shade for each pixel kept, as the Game Boy's tiles, 16 to a row.

    DOC Pan Docs: 4 x 4 places of three bytes each, sorted by rows, for contrast and dithering.
    HYPOTHESIS: the voltage is read as 8 bits; the three bytes are limits, and the shade is the
    number of them it is below; a pixel's place is its column and row modulo 4.
    OBSERVED: the game shows shade 0 as white and gives each place three rising limits.
    """
    tiles = bytearray(KEPT // 4)
    for i in range(KEPT):
        x, y = i % SIDE, i // SIDE
        value = min(volts[i] * 256 // FULL_SCALE, 255)
        place = 3 * (4 * (y & 3) + (x & 3))
        shade = sum(value < limit for limit in matrix[place : place + 3])
        at = tile_offset(i)
        tiles[at] |= (shade & 1) << (7 - x % 8)
        tiles[at + 1] |= (shade >> 1) << (7 - x % 8)
    return bytes(tiles)


def tile_offset(pixel: int) -> int:
    """Where the byte with the low bit of a pixel's shade is, from $A000. OBSERVED: the game shows
    the bytes from $A100 as a picture of 16 x 14 tiles, row by row."""
    x, y = pixel % SIDE, pixel // SIDE
    return (y // 8 * 16 + x // 8) * 16 + y % 8 * 2


class PocketCamera(Cartridge):
    """The controller (DOC Pan Docs unless marked).

    $0000-$1FFF takes $0A to open the RAM for writing; reading needs nothing. $2000-$3FFF is the ROM
    bank, 6 bits, 0 allowed. $4000-$5FFF is the RAM bank, 4 bits, or with bit 4 set the registers,
    54 of them, again every $80 bytes: A000 starts and stops a capture and reads back in its low
    three bits, bit 0 as 1 while the chip works; A001-A005 are the sensor's; A006-A035 the dither
    matrix. The others read 0.

    While a capture runs the RAM reads 0 and takes no writes. Clearing bit 0 stops it and opens the
    RAM, and setting it again goes on with the settings it began with.

    OBSERVED: after each capture for its black level the game reads bank 0's $A002, $A004, $A006 and
    $A008, which it has not written, and moves Vref and the offset by them until they change. Those
    are the first tile's rows 1-4 if the sensor's first eight rows go to $A000-$A0FF, right before
    the picture: HYPOTHESIS, against Pan Docs, which has the controller leave these rows out.

    ``light`` is the input: 128 rows of 128 values from 0 (dark) to 255, the top left first, as the
    player sees the scene. Any host may set it at any time.

    HYPOTHESIS: any value but $0A locks the RAM; bits 6-7 of the ROM bank and 5-7 of the RAM bank do
    nothing, nor do writes to $6000-$7FFF; a stopped capture stands still, exposure and
    all, and loses the clock it was in; bit 0 written as 1 during a capture changes nothing.
    STAND-INS: the light is the one at the start of the capture; there is no noise; the RAM takes
    writes whatever PHI is (DOC: a real one only while PHI is high).
    NOT MODELLED: Pan Docs says a capture's time also depends on N, and not by how much in the part
    read here.
    """

    _FIELDS = (
        "ram_open", "romb", "select", "phi_t", "working", "unfinished", "since", "clock",
        "read_from", "stored",
    )  # fmt: skip

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        self.ram = bytearray(0x20000)
        self.ram_open = False
        self.romb = 1
        self.select = 0
        self.registers = bytearray(0x36)
        self.phi_t = 4  # T-cycles of real time in a cycle of PHI: 2 at double speed
        self.working = False  # A000 bit 0 as it reads
        self.unfinished = False  # a capture runs or stands stopped
        self.since = 0  # the T-cycle the sensor's clock was counted up to
        self.clock = 0  # sensor clocks into the capture
        self.read_from = 0  # the clock the first pixel begins at
        self.stored = 0  # pixels in the RAM so far
        self.taken = bytes(KEPT // 4)  # the capture's tiles, on their way there
        self._light = built_in_picture()

    @property
    def light(self) -> bytes:
        return self._light

    @light.setter
    def light(self, values: Iterable[int]) -> None:
        light = bytes(values)  # a ValueError if one is not in 0-255
        if len(light) != PIXELS:
            raise ValueError(f"the sensor needs {PIXELS} values of light, not {len(light)}")
        self._light = light

    # ----- the capture ------------------------------------------------------------------------

    def set_phi(self, phi_t: int, t: int) -> None:
        """HYPOTHESIS: a capture under way goes on at the new speed from here; its light stays as
        the speed at its start made it."""
        self.tick_to(t)
        self.phi_t = phi_t

    def _start(self, t: int) -> None:
        self.since = t
        if self.unfinished:
            return
        steps = self.registers[2] << 8 | self.registers[3]
        # HYPOTHESIS, from DOC Pan Docs' advice to double the steps at double speed: the light
        # gathered follows the real time, and a step is then half as long
        volts = sense(self._light, self.registers[:6], steps * self.phi_t)
        self.taken = dither(volts, self.registers[6:])
        self.clock = self.stored = 0
        self.read_from = SETUP_CLOCKS + steps * STEP_CLOCKS
        self.unfinished = True

    def tick_to(self, t: int) -> None:
        if not self.working:
            return
        clocks = (t - self.since) // (2 * self.phi_t)
        self.since += clocks * 2 * self.phi_t
        self.clock += clocks
        # DOC p. 17: a pixel a clock, row by row; Pan Docs: each is written as it is read
        done = min(max(0, self.clock - self.read_from), PIXELS)
        for i in range(self.stored, min(done, KEPT)):
            at, bit = tile_offset(i), 0x80 >> i % 8
            for plane in (at, at + 1):
                self.ram[plane] = self.ram[plane] & ~bit | self.taken[plane] & bit
        self.stored = done
        if done == PIXELS:
            self.working = self.unfinished = False

    # ----- the bus ----------------------------------------------------------------------------

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.romb & self.rom_mask) << 14) | (address & 0x3FFF)]
        if 0xA000 <= address < 0xC000:
            self.tick_to(t)
            if self.select & 0x10:
                return self.registers[0] & 0x06 | self.working if not address & 0x7F else 0x00
            if self.working:
                return 0x00
            return self.ram[self.select << 13 | (address & 0x1FFF)]
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address < 0x2000:
            self.ram_open = value == 0x0A
        elif address < 0x4000:
            self.romb = value & 0x3F
        elif address < 0x6000:
            self.select = value & 0x1F
        elif 0xA000 <= address < 0xC000:
            self.tick_to(t)
            if self.select & 0x10:
                register = address & 0x7F
                if register < len(self.registers):
                    self.registers[register] = value
                if register == 0:
                    if value & 1 and not self.working:
                        self._start(t)
                    self.working = bool(value & 1)
            elif self.ram_open and not self.working:
                self.ram[self.select << 13 | (address & 0x1FFF)] = value

    # ----- persistence ------------------------------------------------------------------------

    def save_state(self) -> bytes:
        """The chip's fields and registers, the capture on its way, the light, the RAM."""
        return pack(self, self._FIELDS) + self.registers + self.taken + self._light + self.ram

    def load_state(self, data: bytes) -> None:
        sizes = [len(self.registers), len(self.taken), len(self._light), len(self.ram)]
        if len(data) != len(self._FIELDS) * FIELD + sum(sizes):
            raise ValueError("not a state of this camera cartridge")
        rest = unpack(self, self._FIELDS, data)
        parts = []
        for size in sizes:
            parts.append(rest[:size])
            rest = rest[size:]
        self.registers[:], self.taken, self._light, self.ram[:] = parts
