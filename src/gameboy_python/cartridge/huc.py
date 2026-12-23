# SPDX-License-Identifier: MIT
"""Hudson's cartridge chips, HuC1 and HuC3 (docs/cartridge.md "HuC1 and HuC3").

No test program checked on these chips is known, so nothing here is TEST ROM. Two sources, both
read for facts only:

- DOC: Pan Docs HuC1.md (after jrra, 2015) and HuC3.md.
- THREAD: the gbdev forum thread 744 that Pan Docs cites, where endrift, CasualPokePlayer, sfiera
  and cuavas report what they read out of real HuC3 cartridges (2020-2024): their readings, not
  ours.

What neither says is marked HYPOTHESIS or STAND-IN where it is decided.
"""

from __future__ import annotations

from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

#: T-cycles in a minute of the board's count (4.194304 MHz)
MINUTE_T = 60 * 4_194_304
MINUTES_PER_DAY = 1440
#: the day counter is three nybbles (DOC): the clock's whole range in minutes
CLOCK_RANGE = 4096 * MINUTES_PER_DAY


class HuC1(Cartridge):
    """HuC1: banks and an infrared port (DOC, all of it unless marked).

    $0000-$1FFF selects what $A000-$BFFF shows: $0E the infrared register, anything else the RAM,
    which has no write protection. $2000-$3FFF is the ROM bank (6 bits), $4000-$5FFF the RAM bank
    (2 bits), and $6000-$7FFF does nothing. The infrared register reads $C1 when the receiver sees
    light and $C0 when it does not; bit 0 of a write drives the transmitter.

    HYPOTHESIS: ROM bank 0 stays 0 at $4000 (the documents do not say that it reads as 1, as an
    MBC1's does), and power-on is RAM mode, ROM bank 1, RAM bank 0.
    STAND-IN: nothing is on the other side of the infrared port, so ``light`` stays False.
    """

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        self.ir_mode = False
        self.romb = 1
        self.ramb = 0
        self.ir_led = False  # what the cartridge sends
        self.light = False  # what it sees

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.romb & self.rom_mask) << 14) | (address & 0x3FFF)]
        if 0xA000 <= address < 0xC000:
            if self.ir_mode:
                return 0xC0 | self.light
            if self.ram:
                return self.ram[((self.ramb << 13) | (address & 0x1FFF)) % len(self.ram)]
            return 0xFF
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address < 0x2000:
            self.ir_mode = value == 0x0E
        elif address < 0x4000:
            self.romb = value & 0x3F
        elif address < 0x6000:
            self.ramb = value & 0x03
        elif 0xA000 <= address < 0xC000:
            if self.ir_mode:
                self.ir_led = bool(value & 1)
            elif self.ram:
                self.ram[((self.ramb << 13) | (address & 0x1FFF)) % len(self.ram)] = value

    def save_state(self) -> bytes:
        """The chip's registers, then the RAM."""
        return bytes((self.ir_mode, self.romb, self.ramb, self.ir_led, self.light)) + self.ram

    def load_state(self, data: bytes) -> None:
        if len(data) != 5 + len(self.ram):
            raise ValueError("not a state of this HuC1 cartridge")
        self.ir_mode, self.ir_led, self.light = bool(data[0]), bool(data[3]), bool(data[4])
        self.romb, self.ramb = data[1], data[2]
        self.ram[:] = data[5:]


#: what follows the RAM in a HuC3 save: a tag, the 256 nybbles two to a byte (low one first), and
#: the T-cycles into the running minute. This repository's own layout, not another emulator's.
HUC3_TAG = b"HuC3\x01\0\0\0"
HUC3_TRAILER = len(HUC3_TAG) + 128 + 4


class HuC3(Cartridge):
    """HuC3: banks, infrared, and a small processor that keeps the time and plays tones.

    $0000-$1FFF, low four bits, selects what $A000-$BFFF shows (DOC): $0 the RAM, read only; $A the
    RAM; $B command and argument; $C command and response; $D the semaphore; $E infrared; the rest
    nothing ($FF). $2000-$3FFF is the ROM bank (7 bits; 0 is allowed), $4000-$5FFF the RAM bank (2
    bits), $6000-$7FFF does nothing. In a register, bit 7 is not connected and reads 1.

    A command waits in $B (bits 6-4 the command, 3-0 the argument) until a write to $D with bit 0
    clear runs it. The processor's 256 nybbles are ``memory``: the clock is at $10-$15 (three
    nybbles of minutes in the day, three of days, low first) and is copied to and from $00-$05.

    The clock counts the board's own T-cycles, so a run repeats exactly.

    STAND-INS, each of which a real cartridge does otherwise:
    - a command takes no time, so the semaphore always reads ready (THREAD: a short wait that
      varies, and a long one while a tone plays);
    - no tone is heard: ``tone`` and ``tones`` record what was asked for, and nothing else happens;
    - an alarm in $20-$FF that comes due does nothing (THREAD: it rings with the console off, or
      with $07 set to 1);
    - time does not pass while the console is off;
    - nothing is on the other side of the infrared port, so ``light`` stays False;
    - the read-only nybbles $08-$1F are 0 but for the clock and the four that never change.
    """

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        # HYPOTHESIS: power-on selects the RAM read only, ROM bank 1, RAM bank 0
        self.mode = 0
        self.romb = 1
        self.ramb = 0
        self.ir_led = False
        self.light = False
        # the processor's side
        self.command = 0  # as written to $B, 7 bits
        self.response = 0  # 4 bits
        self.index = 0  # the access address
        self.memory = bytearray(256)
        self.memory[0x09] = 1  # THREAD: $08-$09 always read 0, 1 and $1E-$1F always $E, 1
        self.memory[0x1E], self.memory[0x1F] = 0xE, 1
        self.tone_armed = False  # one of the two commands that start a tone has been given
        self.tone: tuple[int, int] | None = None  # the last tone started: ($26, $27)
        self.tones = 0  # how many were started
        self.now = 0  # the T-cycle count the clock has reached
        self.phase = 0  # T-cycles into the running minute

    # ----- the clock ----------------------------------------------------------------------

    def _get(self, start: int) -> int:
        """Three nybbles, the low one first."""
        m = self.memory
        return m[start] | m[start + 1] << 4 | m[start + 2] << 8

    def _put(self, start: int, value: int) -> None:
        for i in range(3):
            self.memory[start + i] = value >> 4 * i & 0x0F

    def _clock_minutes(self) -> int:
        return self._get(0x13) * MINUTES_PER_DAY + self._get(0x10)

    def tick_to(self, t: int) -> None:
        """Bring the clock up to ``t``. A ``t`` below the last one is a new power-on (the board
        counts from 0 again): the clock goes on from where it was.

        The chip hears the time only here and when it is given a command. A host that moves one
        cartridge object from board to board calls this with the old board's ``t`` first, or the
        time since the last command is lost (docs/cartridge.md "The connector")."""
        self.phase += t - self.now if t >= self.now else t
        self.now = t
        if self.phase >= MINUTE_T:
            minutes, self.phase = divmod(self.phase, MINUTE_T)
            total = (self._clock_minutes() + minutes) % CLOCK_RANGE
            self._put(0x10, total % MINUTES_PER_DAY)
            self._put(0x13, total // MINUTES_PER_DAY)

    def _set_clock(self) -> None:
        """Extended command 1: $00-$05 to the clock, and the event time at $58-$5D moved by as
        much, so that the time left until it stays the same (DOC).

        THREAD: it does nothing unless $06 is 1 and $07 is 0, and it clears $06. HYPOTHESIS: the
        running minute is not restarted, and bit 3 of $5A, which THREAD found to end the list of
        alarms and not to be part of the time, is left alone.
        """
        memory = self.memory
        if memory[0x06] != 1 or memory[0x07] != 0:
            return
        memory[0x06] = 0
        before = self._clock_minutes()
        memory[0x10:0x16] = memory[0x00:0x06]
        moved = self._clock_minutes() - before
        minutes = self._get(0x58)
        event = self._get(0x5B) * MINUTES_PER_DAY + (minutes & 0x7FF) + moved
        event %= CLOCK_RANGE
        self._put(0x58, event % MINUTES_PER_DAY | minutes & 0x800)
        self._put(0x5B, event // MINUTES_PER_DAY)

    # ----- the commands -------------------------------------------------------------------

    def _execute(self, t: int) -> None:
        self.tick_to(t)
        command, argument = self.command >> 4, self.command & 0x0F
        if command in (0, 1):  # read (THREAD: 0 and 2 are 1 and 3 without the increment)
            self.response = self.memory[self.index]
        elif command in (2, 3):  # write
            if self.index == 0x07:
                self.memory[0x07] = argument & 1  # THREAD: one bit is there
            elif not 0x08 <= self.index < 0x20:  # THREAD: $08-$1F are read only
                self.memory[self.index] = argument
        elif command == 4:
            self.index = self.index & 0xF0 | argument
        elif command == 5:
            self.index = self.index & 0x0F | argument << 4
        elif command == 6:
            self._extended(argument)
        # 7: THREAD: no effect seen
        if command in (1, 3):
            self.index = self.index + 1 & 0xFF

    def _extended(self, argument: int) -> None:
        # HYPOTHESIS: another extended command between the two of a tone starts the pair again
        armed, self.tone_armed = self.tone_armed, False
        if argument == 0:  # the clock to $00-$05 (THREAD: $06 and $07 are left alone)
            self.memory[0x00:0x06] = self.memory[0x10:0x16]
        elif argument == 1:
            self._set_clock()
        elif argument == 2:  # "some kind of status request": the games wait for 1 (DOC)
            self.response = 1
        elif argument == 0x0E:  # the second of two starts the tone in $26-$27 (DOC)
            if not armed:
                self.tone_armed = True
            elif self.memory[0x27]:  # 1 a built-in tone, 2 and up data in this memory (THREAD)
                self.tone = (self.memory[0x26], self.memory[0x27])
                self.tones += 1
                self.memory[0x00:0x07] = bytes(7)  # THREAD: a tone clears $00-$06

    # ----- the bus ------------------------------------------------------------------------

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.romb & self.rom_mask) << 14) | (address & 0x3FFF)]
        if 0xA000 <= address < 0xC000:
            mode = self.mode
            if mode in (0x0, 0xA):
                if self.ram:
                    return self.ram[((self.ramb << 13) | (address & 0x1FFF)) % len(self.ram)]
                return 0xFF
            # THREAD: $D shows $B's bits 2-6 with bit 1 high; $E shows $C's bits 2-6
            if mode == 0xB:
                return 0x80 | self.command
            shown = 0x80 | self.command & 0x70 | self.response
            if mode == 0xC:
                return shown
            if mode == 0xD:
                return 0x83 | self.command & 0x7C
            if mode == 0xE:
                return shown & 0xFC | self.light
            return 0xFF
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address < 0x2000:
            self.mode = value & 0x0F
        elif address < 0x4000:
            self.romb = value & 0x7F
        elif address < 0x6000:
            self.ramb = value & 0x03
        elif 0xA000 <= address < 0xC000:
            if self.mode == 0xA:
                if self.ram:
                    self.ram[((self.ramb << 13) | (address & 0x1FFF)) % len(self.ram)] = value
            elif self.mode == 0xB:
                self.command = value & 0x7F
            elif self.mode == 0xD:
                if not value & 1:
                    self._execute(t)
            elif self.mode == 0xE:
                self.ir_led = bool(value & 1)

    # ----- persistence --------------------------------------------------------------------

    def save_ram(self) -> bytes | None:
        """The RAM, then the processor's memory and the running minute (``HUC3_TAG``), as of the
        last ``tick_to``."""
        m = self.memory
        packed = bytes(m[i] | m[i + 1] << 4 for i in range(0, 256, 2))
        return bytes(self.ram) + HUC3_TAG + packed + self.phase.to_bytes(4, "little")

    def load_ram(self, data: bytes) -> bool:
        """A save of this class, or bare RAM (the clock then starts from day 0)."""
        size = len(self.ram)
        fits = super().load_ram(data[:size])
        trailer = data[size:]
        if len(trailer) == HUC3_TRAILER and trailer.startswith(HUC3_TAG):
            packed = trailer[len(HUC3_TAG) : -4]
            self.memory[:] = bytes(n for b in packed for n in (b & 0x0F, b >> 4))
            self.phase = int.from_bytes(trailer[-4:], "little") % MINUTE_T
            return fits
        return fits and not trailer

    def save_state(self) -> bytes:
        """The chip's registers and counters, the processor's memory, then the RAM."""
        tone = self.tone or (0, 0)
        registers = (
            self.mode, self.romb, self.ramb, self.ir_led, self.light, self.command, self.response,
            self.index, self.tone_armed, self.tone is not None, *tone,
        )  # fmt: skip
        counters = b"".join(n.to_bytes(8, "little") for n in (self.tones, self.now, self.phase))
        return bytes(registers) + counters + self.memory + self.ram

    def load_state(self, data: bytes) -> None:
        if len(data) != 12 + 24 + 256 + len(self.ram):
            raise ValueError("not a state of this HuC3 cartridge")
        self.mode, self.romb, self.ramb = data[0], data[1], data[2]
        self.ir_led, self.light = bool(data[3]), bool(data[4])
        self.command, self.response, self.index = data[5], data[6], data[7]
        self.tone_armed = bool(data[8])
        self.tone = (data[10], data[11]) if data[9] else None
        self.tones, self.now, self.phase = (
            int.from_bytes(data[i : i + 8], "little") for i in (12, 20, 28)
        )
        self.memory[:] = data[36:292]
        self.ram[:] = data[292:]
