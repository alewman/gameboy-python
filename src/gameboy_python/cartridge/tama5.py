# SPDX-License-Identifier: MIT
"""Bandai's TAMA5 cartridge (docs/cartridge.md "TAMA5").

One game has it, Game de Hakken!! Tamagotchi - Osutchi to Mesutchi. The TAMA5 is only the chip on
the connector; behind it a small processor with its own program (TAMA6) keeps 32 bytes of RAM, a
Toshiba TC8521AM clock and a buzzer. No test program checked on it is known and Pan Docs has no
page, so nothing here is TEST ROM or DOC. The one source, read for facts only:

- THREAD: the gbdev forum thread 469, where endrift, skaman, CasualPokePlayer and Lesserkuma
  report what they read out of real cartridges (2017-2022): their readings, not ours, and its
  authors call it unfinished.

What it does not say is marked HYPOTHESIS or STAND-IN where it is decided.
"""

from __future__ import annotations

from gameboy_python.cartridge.chipstate import FIELD, pack, unpack
from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

SECOND_T = 4_194_304
RAM_SIZE = 32

TIMER, ALARM = 0, 1  # the clock's pages; 2 and 3 are free memory
PAGES, PAGE_SIZE = 4, 13
#: THREAD: the bits that exist in each register of the two pages; the others read 0
WIRED = (
    (15, 7, 15, 7, 15, 3, 7, 15, 3, 15, 1, 15, 15),
    (0, 0, 15, 7, 15, 3, 7, 15, 3, 0, 1, 3, 0),
    (15,) * PAGE_SIZE,
    (15,) * PAGE_SIZE,
)

#: THREAD: what follows a units digit, and whether it carries, also from $A-$F, which no clock
#: shows but a program can write (minutes, measured by endrift)
UNITS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 0xB, 6, 0xD, 4, 0xF, 2)
UNITS_CARRY = 0b1010_1010_0000_0000
#: the same for a tens digit of minutes: 5 to 0, 6 to 7 and 7 to 2
TENS = (1, 2, 3, 4, 5, 0, 7, 2)
TENS_CARRY = 0b1010_0000

DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


class Clock:
    """The TC8521AM: four pages of 13 nybbles, the time in the first (THREAD unless marked).

    Page 0: seconds, minutes, hours, day of the week, day, month, year, each a units digit and,
    but for the day of the week, a tens digit. Page 1: the alarm at the same places, the 24-hour
    switch at $A and the leap year counter at $B (0 in a leap year).

    The time counts the board's own T-cycles, so a run repeats exactly.

    HYPOTHESIS: seconds carry as minutes were measured to; the days of a month, and the leap
    counter's step at each new year, are the calendar's; the year's two digits both step as a
    units digit does (Lesserkuma: $F9 goes on to $20, as this gives); power-on is 0:00 on day 1
    of month 1 of year 0, counting, in 24-hour mode.
    STAND-INS: no time passes while the console is off, and an alarm does nothing.
    """

    _FIELDS = ("counting", "alarm_on", "now", "phase")

    def __init__(self) -> None:
        self.pages = bytearray(PAGES * PAGE_SIZE)
        self.pages[7] = self.pages[9] = 1
        self.pages[PAGE_SIZE + 0xA] = 1
        self.counting = True
        self.alarm_on = False
        self.now = 0  # the T-cycle count reached
        self.phase = 0  # T-cycles into the running second

    def tick_to(self, t: int) -> None:
        """Bring the time up to ``t``. A ``t`` below the last one is a new power-on (the board
        counts from 0 again): the clock goes on from where it was. As for a HuC3, a host that
        moves one cartridge object to another board calls this with the old board's ``t`` first."""
        passed = t - self.now if t >= self.now else t
        self.now = t
        if self.counting:
            seconds, self.phase = divmod(self.phase + passed, SECOND_T)
            for _ in range(seconds):
                self._second()

    def read(self, page: int, register: int) -> int:
        return self.pages[page * PAGE_SIZE + register] if register < PAGE_SIZE else 0

    def write(self, page: int, register: int, value: int) -> None:
        if register < PAGE_SIZE:  # $D-$F, the shared ones: TAMA6 lets no direct write through
            self.pages[page * PAGE_SIZE + register] = value & WIRED[page][register]

    def _step(self, at: int, tens: tuple[int, ...], carries: int) -> bool:
        """One more on the two digits at ``at``; true when the tens digit carries."""
        p = self.pages
        units = p[at]
        p[at] = UNITS[units]
        if not UNITS_CARRY >> units & 1:
            return False
        digit = p[at + 1]
        p[at + 1] = tens[digit]
        return bool(carries >> digit & 1)

    def _second(self) -> None:
        if self._step(0, TENS, TENS_CARRY) and self._step(2, TENS, TENS_CARRY) and self._hour():
            self._day()

    def hour(self) -> int:
        """0-23 (THREAD: in 12-hour mode bit 1 of the tens digit is PM)."""
        p = self.pages
        if p[PAGE_SIZE + 0xA]:
            return p[4] + 10 * p[5]
        return (p[4] + 10 * (p[5] & 1)) % 12 + 12 * (p[5] >> 1)

    def put_hour(self, hour: int) -> None:
        if self.pages[PAGE_SIZE + 0xA]:
            tens, units = divmod(hour, 10)
        else:  # HYPOTHESIS: 0:00 and 12:00 show 12
            tens, units = divmod(hour % 12 or 12, 10)
            tens |= hour // 12 << 1
        self.pages[4], self.pages[5] = units, tens

    def _hour(self) -> bool:
        hour = self.hour() + 1
        self.put_hour(hour if hour < 24 else 0)
        return hour >= 24

    def _day(self) -> None:
        p = self.pages
        p[6] = (p[6] + 1) % 7
        day, month = p[7] + 10 * p[8] + 1, p[9] + 10 * p[10]
        leap = p[PAGE_SIZE + 0xB] == 0
        days = 29 if month == 2 and leap else DAYS[month - 1] if 1 <= month <= 12 else 31
        if day > days:
            day, month = 1, month + 1
            if month > 12:
                month = 1
                p[PAGE_SIZE + 0xB] = p[PAGE_SIZE + 0xB] + 1 & 3
                self._step(0xB, UNITS, 0)
        p[7], p[8] = day % 10, day // 10
        p[9], p[10] = month % 10, month // 10


#: what follows the 32 bytes of RAM in a save: a tag, two switches, the 52 nybbles of the clock,
#: and the T-cycles into the running second. This repository's own layout.
TAMA5_TAG = b"TAMA5\x01\0\0"
TAMA5_TRAILER = len(TAMA5_TAG) + 1 + PAGES * PAGE_SIZE + 4


class TAMA5(Cartridge):
    """TAMA5 and the processor behind it (THREAD unless marked).

    $A001 takes a register's number and $A000 its nybble: $0-$1 the ROM bank (5 bits), $4-$5 the
    data in, $6-$7 the command, $C-$D the data out; low nybble first but for $6-$7. $A must be
    chosen once before anything else answers, and reads $1 when the processor is ready. Bits 4-7
    of a read are not connected and read 1. A write to $7 runs the command: $00-$1F stores the
    byte in RAM, $20-$3F fetches one, $40-$6F are the processor's own, $70-$7F come back as they
    are, and $80-$BF reach the clock's registers (command bit 0 reads, bits 1-2 are the page, the
    register is in $4 and the value in $5).

    HYPOTHESIS: bit 0 of the address counts and no other ($A000 and $A001 up to $BFFF); a write
    before $A is chosen is lost; registers with no meaning read $F; power-on is ROM bank 0;
    commands with no known answer leave the data out as it was.
    STAND-INS, each of which a real cartridge does otherwise: a command takes no time, so $A
    always reads ready; the processor keeps no copy of the hours and minutes of its own (THREAD:
    it does, and goes on giving the old ones after a direct write to the clock); no buzzer is
    heard; command $43, seen in use, does nothing; before $A is chosen reads are $F0 (THREAD: $F0
    and $FF by turns).
    """

    _FIELDS = ("romb", "register", "unlocked", "data_in", "command", "data_out")

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        self.ram = bytearray(RAM_SIZE)  # the header's RAM size is 0
        self.romb = 0
        self.register = 0
        self.unlocked = False
        self.data_in = 0
        self.command = 0
        self.data_out = 0
        self.clock = Clock()

    def tick_to(self, t: int) -> None:
        self.clock.tick_to(t)

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.romb & self.rom_mask) << 14) | (address & 0x3FFF)]
        if 0xA000 <= address < 0xC000:
            if not self.unlocked:
                return 0xF0
            if address & 1:
                return 0xFF
            if self.register == 0xA:
                return 0xF1
            if self.register == 0xC:
                return 0xF0 | self.data_out & 0x0F
            if self.register == 0xD:
                return 0xF0 | self.data_out >> 4
            return 0xFF
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if not 0xA000 <= address < 0xC000:
            return
        if address & 1:
            self.register = value & 0x0F
            if self.register == 0xA:
                self.unlocked = True
            return
        if not self.unlocked:
            return
        nybble = value & 0x0F
        if self.register == 0x0:
            self.romb = self.romb & 0x10 | nybble
        elif self.register == 0x1:
            self.romb = self.romb & 0x0F | (nybble & 1) << 4
        elif self.register == 0x4:
            self.data_in = self.data_in & 0xF0 | nybble
        elif self.register == 0x5:
            self.data_in = self.data_in & 0x0F | nybble << 4
        elif self.register == 0x6:
            self.command = self.command & 0x0F | nybble << 4
        elif self.register == 0x7:
            self.command = self.command & 0xF0 | nybble
            self.clock.tick_to(t)
            self._execute()

    def _execute(self) -> None:
        command = self.command
        if command < 0x20:
            self.ram[command] = self.data_in
        elif command < 0x40:
            self.data_out = self.ram[command & 0x1F]
        elif command < 0x70:
            self._processor(command)
        elif command < 0x80:
            self.data_out = command
        elif command < 0xC0:
            page, register = command >> 1 & 3, self.data_in & 0x0F
            if command & 1:
                self.data_out = self.clock.read(page, register)
            else:
                self.clock.write(page, register, self.data_in >> 4)

    def _processor(self, command: int) -> None:
        """TAMA6's own commands; values are two decimal digits."""
        clock = self.clock
        p = clock.pages
        units, tens = self.data_in & 0x0F, self.data_in >> 4
        if command == 0x40:
            clock.counting = False
        elif command == 0x41:
            clock.counting = True
            clock.phase = p[0] = p[1] = 0  # HYPOTHESIS: the part of a second too
        elif command == 0x44:
            clock.write(TIMER, 2, units)
            clock.write(TIMER, 3, tens)
        elif command == 0x45:  # HYPOTHESIS: hours are 0-23 here in either mode
            clock.put_hour((units + 10 * tens) % 24)
        elif command == 0x46:
            self.data_out = p[2] | p[3] << 4
        elif command == 0x47:
            hour = clock.hour()
            self.data_out = hour % 10 | hour // 10 << 4
        elif command == 0x50:
            clock.alarm_on = False
        elif command == 0x51:
            clock.alarm_on = True

    # ----- persistence --------------------------------------------------------------------

    def save_ram(self) -> bytes | None:
        """The RAM, then the clock (``TAMA5_TAG``), as of the last ``tick_to``."""
        clock = self.clock
        switches = bytes((clock.counting | clock.alarm_on << 1,))
        phase = clock.phase.to_bytes(4, "little")
        return bytes(self.ram) + TAMA5_TAG + switches + clock.pages + phase

    def load_ram(self, data: bytes) -> bool:
        """A save of this class, or bare RAM (the clock is then left as it is)."""
        fits = super().load_ram(data[:RAM_SIZE])
        trailer = data[RAM_SIZE:]
        if len(trailer) == TAMA5_TRAILER and trailer.startswith(TAMA5_TAG):
            clock, rest = self.clock, trailer[len(TAMA5_TAG) :]
            clock.counting, clock.alarm_on = bool(rest[0] & 1), bool(rest[0] & 2)
            for i, value in enumerate(rest[1:-4]):
                clock.pages[i] = value & WIRED[i // PAGE_SIZE][i % PAGE_SIZE]
            clock.phase = int.from_bytes(rest[-4:], "little") % SECOND_T
            return fits
        return fits and not trailer

    def save_state(self) -> bytes:
        """The registers, the clock's, its pages, then the RAM."""
        clock = self.clock
        registers = pack(self, self._FIELDS) + pack(clock, Clock._FIELDS)
        return registers + clock.pages + self.ram

    def load_state(self, data: bytes) -> None:
        clock = self.clock
        fields = (len(self._FIELDS) + len(Clock._FIELDS)) * FIELD
        if len(data) != fields + len(clock.pages) + RAM_SIZE:
            raise ValueError("not a state of this TAMA5 cartridge")
        data = unpack(clock, Clock._FIELDS, unpack(self, self._FIELDS, data))
        clock.pages[:] = data[:-RAM_SIZE]
        self.ram[:] = data[-RAM_SIZE:]
