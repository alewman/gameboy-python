# SPDX-License-Identifier: MIT
"""MBC7: a tilt sensor and a serial EEPROM in place of RAM (docs/cartridge.md "MBC7").

No test program checked on this chip is known, so nothing here is TEST ROM. The sources, all read
for facts only:

- DOC: Pan Docs MBC7.md, and Microchip's data sheet DS21712C for the 93LC56 and 93LC66.
- THREAD: the gbdev forum thread 448 that Pan Docs cites, where endrift, Tauwasser, skaman and
  bbbbbr report what they found on real cartridges (2017-2025): their readings, not ours.

What none of them says is marked HYPOTHESIS or STAND-IN where it is decided.
"""

from __future__ import annotations

from gameboy_python.cartridge.chipstate import FIELD, pack, unpack
from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

T_PER_MS = 4194  # 4.194304 MHz
#: how long programming takes, the data sheet's typical times: a word, ERAL, WRAL
WORD_T, ERASE_ALL_T, WRITE_ALL_T = 4 * T_PER_MS, 8 * T_PER_MS, 16 * T_PER_MS

IDLE, COMMAND, DATA, READING, LOADED = range(5)


class Eeprom:
    """A 93LC56 (128 words) or 93LC66 (256 words) wired for 16-bit words (DOC, the data sheet,
    unless marked).

    CS, CLK and DI are pins the CPU drives; an instruction is shifted in on CLK's rising edges
    while CS is high: a start bit 1, two bits of opcode, eight of address (the 93LC56 ignores the
    top one), then 16 of data for WRITE and WRAL. READ shifts a 0 and then the word out, high bit
    first, and goes on with the next word for as long as it is clocked. The other instructions
    that change the memory start when CS falls, take milliseconds, and need EWEN first; with CS
    high again, DO is 0 until they are done. An instruction cut short does nothing.

    DO floats at other times. HYPOTHESIS: it then reads 1, as if pulled up (THREAD: a game waits
    for a 1 there after raising CS).
    HYPOTHESIS: clocks while the chip is busy are lost; clocks after the last data bit, before CS
    falls, do not cancel the write (the data sheet forbids them).
    """

    _FIELDS = (
        "cs", "clk", "di", "phase", "shift", "count", "pending", "enabled", "busy_from",
        "busy_until",
    )  # fmt: skip

    def __init__(self, words: int) -> None:
        self.words = words
        self.data = bytearray(b"\xff" * (2 * words))  # an erased word is $FFFF; low byte first
        self.cs = self.clk = self.di = False
        self.phase = IDLE
        self.shift = 0  # the bits taken in, or the word going out
        self.count = 0  # how many of them
        self.pending = 0  # the instruction (10 bits) being carried out
        self.enabled = False  # EWEN given; off at power-on
        self.busy_from = self.busy_until = 0

    def _word(self, index: int) -> int:
        at = index % self.words * 2
        return self.data[at] | self.data[at + 1] << 8

    def _store(self, index: int, value: int) -> None:
        at = index % self.words * 2
        self.data[at], self.data[at + 1] = value & 0xFF, value >> 8

    def busy(self, t: int) -> bool:
        return self.busy_from <= t < self.busy_until  # a new power-on counts from 0 again

    def drive(self, cs: bool, clk: bool, di: bool, t: int) -> None:
        """Set the three input pins."""
        if not cs:
            if self.phase == LOADED and self.enabled:
                self._program(t)
            self.phase = IDLE
        elif self.cs and clk and not self.clk and not self.busy(t):
            self._clock(di)
        self.cs, self.clk, self.di = cs, clk, di

    def output(self, t: int) -> int:
        """The DO pin."""
        if not self.cs:
            return 1
        if self.phase == READING:
            # before the first clock of the word: the dummy 0
            return self.shift >> (16 - self.count) & 1 if self.count else 0
        return 0 if self.busy(t) else 1

    def _clock(self, di: bool) -> None:
        if self.phase == IDLE:
            if di:  # the start bit
                self.phase, self.shift, self.count = COMMAND, 0, 0
        elif self.phase == READING:
            if self.count == 16:
                self.pending += 1  # the next word follows without a gap
                self.shift, self.count = self._word(self.pending), 0
            self.count += 1
        elif self.phase in (COMMAND, DATA):
            self.shift, self.count = self.shift << 1 | di, self.count + 1
            if self.phase == DATA and self.count == 16:
                self.phase = LOADED
            elif self.phase == COMMAND and self.count == 10:
                self._decode(self.shift)

    def _decode(self, command: int) -> None:
        self.pending = command
        opcode, wide = command >> 8, command >> 6
        self.shift = self.count = 0
        if opcode == 2:  # READ
            self.pending = command & 0xFF
            self.phase, self.shift = READING, self._word(self.pending)
        elif opcode == 1 or wide == 1:  # WRITE, WRAL
            self.phase = DATA
        elif opcode == 3 or wide == 2:  # ERASE, ERAL
            self.phase, self.shift = LOADED, 0xFFFF
        else:  # EWEN, EWDS: done at once
            self.enabled = wide == 3
            self.phase = IDLE

    def _program(self, t: int) -> None:
        if self.pending >> 8:
            self._store(self.pending & 0xFF, self.shift)
            took = WORD_T
        else:
            for index in range(self.words):
                self._store(index, self.shift)
            took = WRITE_ALL_T if self.pending >> 6 == 1 else ERASE_ALL_T
        self.busy_from, self.busy_until = t, t + took

    def save_state(self) -> bytes:
        return pack(self, self._FIELDS) + self.data

    def load_state(self, data: bytes) -> None:
        self.data[:] = unpack(self, self._FIELDS, data)


#: what the sensor reads lying flat, and how much 1 g of gravity adds or takes away (DOC)
LEVEL, GRAVITY = 0x81D0, 0x70
ERASED = 0x8000


class MBC7(Cartridge):
    """MBC7 (DOC unless marked).

    $0000-$1FFF takes $0A and $4000-$5FFF takes $40 to switch on the registers at $A000-$AFFF
    (anything else switches them off); $2000-$3FFF is the ROM bank, 7 bits. The registers are
    chosen by address bits 4-7: $0 and $1 latch the sensor ($55 to $0 erases, then $AA to $1 takes
    one sample, which stays until the next $55), $2-$3 its X, $4-$5 its Y (low byte first), $6
    reads 0, $8 is the EEPROM's pins: bit 7 CS, 6 CLK, 1 DI, 0 DO (THREAD: the three inputs read
    back). The rest and $B000-$BFFF read $FF.

    ``tilt_x`` and ``tilt_y`` are the input: whole counts of the sensor, 0 lying flat, ``GRAVITY``
    for 1 g, positive tilted to the right and up (away from the player). X falls to the right and
    Y rises to the top.

    HYPOTHESIS: ROM bank 0 stays 0 at $4000 (Pan Docs: "needs confirmation"); power-on is bank 1
    with the registers off; bits 2-5 of the EEPROM register read 0.
    STAND-INS: a sample has no noise, however soon the CPU halts after the latch (DOC: it needs 1.2
    ms of the cartridge's clock). The header's type byte promises a rumble motor; no document
    gives it a register, and there is none here.
    """

    _FIELDS = ("enable1", "enable2", "romb", "latched", "x", "y", "tilt_x", "tilt_y")

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        self.enable1 = False
        self.enable2 = False
        self.romb = 1
        self.latched = False
        self.x = self.y = ERASED  # the sample
        self.tilt_x = 0
        self.tilt_y = 0
        # THREAD: the header's RAM size is 0; skaman opened a Command Master (16 Mbit) and found a
        # 93LC66, and tells the two Kirbys (8 Mbit, 93LC56) from it by the ROM size
        self.eeprom = Eeprom(256 if len(self.rom) > 0x100000 else 128)
        self.ram = self.eeprom.data  # what a save file holds

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.romb & self.rom_mask) << 14) | (address & 0x3FFF)]
        if 0xA000 <= address < 0xC000:
            if address >= 0xB000 or not (self.enable1 and self.enable2):
                return 0xFF
            register = address >> 4 & 0x0F
            if register == 2:
                return self.x & 0xFF
            if register == 3:
                return self.x >> 8
            if register == 4:
                return self.y & 0xFF
            if register == 5:
                return self.y >> 8
            if register == 6:
                return 0x00
            if register == 8:
                e = self.eeprom
                return e.cs << 7 | e.clk << 6 | e.di << 1 | e.output(t)
            return 0xFF
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address < 0x2000:
            self.enable1 = value == 0x0A
        elif address < 0x4000:
            self.romb = value & 0x7F
        elif address < 0x6000:
            self.enable2 = value == 0x40
        elif 0xA000 <= address < 0xB000 and self.enable1 and self.enable2:
            register = address >> 4 & 0x0F
            if register == 0:
                if value == 0x55:
                    self.latched = False
                    self.x = self.y = ERASED
            elif register == 1:
                if value == 0xAA and not self.latched:
                    self.latched = True
                    self.x = LEVEL - self.tilt_x & 0xFFFF
                    self.y = LEVEL + self.tilt_y & 0xFFFF
            elif register == 8:
                self.eeprom.drive(bool(value & 0x80), bool(value & 0x40), bool(value & 0x02), t)

    def save_state(self) -> bytes:
        """The chip's registers, then the EEPROM's and its memory."""
        return pack(self, self._FIELDS) + self.eeprom.save_state()

    def load_state(self, data: bytes) -> None:
        fields = len(self._FIELDS) + len(Eeprom._FIELDS)
        if len(data) != fields * FIELD + len(self.ram):
            raise ValueError("not a state of this MBC7 cartridge")
        self.eeprom.load_state(unpack(self, self._FIELDS, data))
