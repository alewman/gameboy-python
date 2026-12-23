# SPDX-License-Identifier: MIT
"""MBC6: two half-size ROM and RAM windows and a flash chip (docs/cartridge.md "MBC6").

One game has it, Net de Get, which downloads mini-games over the Mobile Adapter into the flash.
No test program checked on this chip is known, so nothing here is TEST ROM. The sources, both
read for facts only:

- DOC: Pan Docs MBC6.md.
- THREAD: the gbdev forum thread 544 that Pan Docs cites (endrift, 2018-2020, on a real
  cartridge): another's readings, not ours.

What neither says is marked HYPOTHESIS or STAND-IN where it is decided.
"""

from __future__ import annotations

from gameboy_python.cartridge.chipstate import FIELD, pack, unpack
from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

FLASH_SIZE, SECTOR, PAGE = 0x100000, 0x20000, 0x80
HIDDEN_SIZE = 0x100

ARRAY, IDENTIFY, SHOW_HIDDEN, PROGRAM, STATUS = range(5)
#: the command bytes that want a second one, and the pairs they make ($30 aside; DOC)
FIRST = {0x80, 0x60, 0x77}
SECOND = {(0x80, 0x10), (0x60, 0x04), (0x77, 0x77), (0x60, 0xE0), (0x60, 0x40), (0x60, 0x20)}


class Flash:
    """The Macronix MX29F008TC: 1 MiB in eight sectors, and 256 hidden bytes (DOC, all of it
    unless marked).

    A command is $AA to $5555, $55 to $2AAA and its byte to $5555; those that change the chip
    take the sequence twice. Erasing sets a sector, the chip or the hidden bytes to $FF.
    Programming takes 128 bytes of one aligned block and then one more write to the block's last
    address (anything but $F0), which stores them; it can only clear bits. The chip then reads its
    status until $F0. The hidden bytes and sector 0 can be changed only with ``write_enable`` (the
    /WP pin) high, sector 0 also only while its own lasting protection is off.

    STAND-IN: an operation takes no time, so the status always says finished (bit 7) and never
    a timeout (bit 4).
    HYPOTHESIS: status bit 1 follows the lasting protection of sector 0; that protection is off on
    a new chip; an operation that is not allowed changes nothing and still ends as finished; a
    byte that fits no sequence starts the sequence again; $F0 cancels from anywhere; the
    identity mode reads $00 where no document gives a byte.
    """

    _FIELDS = ("mode", "step", "first", "protected", "hidden_target", "base", "filled")

    def __init__(self) -> None:
        self.data = bytearray(b"\xff" * FLASH_SIZE)
        self.hidden = bytearray(b"\xff" * HIDDEN_SIZE)
        self.protected = False  # sector 0, kept without power
        self.mode = ARRAY
        self.step = 0  # how far into $AA, $55, command
        self.first = 0  # the first command byte of a pair
        self.hidden_target = False  # what PROGRAM is to change
        self.base = -1  # the block being filled
        self.filled = 0  # which of its bytes have been given, one bit each
        self.block = bytearray(b"\xff" * PAGE)

    def read(self, address: int) -> int:
        if self.mode == STATUS:
            return 0x80 | self.protected << 1
        if self.mode == IDENTIFY:
            return {0: 0xC2, 1: 0x81}.get(address & 0x0F, 0x00)
        if self.mode == SHOW_HIDDEN:
            return self.hidden[address % HIDDEN_SIZE]
        return self.data[address]

    def write(self, address: int, value: int, write_enable: bool) -> None:
        if self.mode == PROGRAM:
            self._program(address, value, write_enable)
        elif value == 0xF0:
            self._reset()
        elif self.step == 0:
            self.step = int(address == 0x5555 and value == 0xAA)
        elif self.step == 1:
            self.step = 2 if address == 0x2AAA and value == 0x55 else 0
        else:
            self.step = 0
            self._command(address, value, write_enable)

    def _reset(self) -> None:
        self.mode, self.step, self.first = ARRAY, 0, 0

    def _command(self, address: int, value: int, write_enable: bool) -> None:
        first, self.first = self.first, 0
        if first == 0x80 and value == 0x30:  # the one that takes its place from the address
            self._erase(range(address // SECTOR, address // SECTOR + 1), write_enable)
        elif address != 0x5555:
            return
        elif first == 0:
            if value == 0x90:
                self.mode = IDENTIFY
            elif value == 0xA0:
                self._start_program(hidden=False)
            elif value in FIRST:
                self.first = value
        elif (first, value) in SECOND:
            if value == 0x77:
                self.mode = SHOW_HIDDEN
            elif value == 0xE0:
                self._start_program(hidden=True)
            elif value == 0x10:
                self._erase(range(FLASH_SIZE // SECTOR), write_enable)
            else:  # $04 erases the hidden bytes, $40 and $20 unprotect and protect sector 0
                if write_enable:
                    if value == 0x04:
                        self.hidden[:] = b"\xff" * HIDDEN_SIZE
                    else:
                        self.protected = value == 0x20
                self.mode = STATUS

    def _locked(self, sector: int, write_enable: bool) -> bool:
        return sector == 0 and (self.protected or not write_enable)

    def _erase(self, sectors: range, write_enable: bool) -> None:
        for sector in sectors:
            if not self._locked(sector, write_enable):
                self.data[sector * SECTOR : (sector + 1) * SECTOR] = b"\xff" * SECTOR
        self.mode = STATUS

    def _start_program(self, hidden: bool) -> None:
        self.mode, self.hidden_target = PROGRAM, hidden
        self.base, self.filled = -1, 0
        self.block[:] = b"\xff" * PAGE

    def _program(self, address: int, value: int, write_enable: bool) -> None:
        offset = address % PAGE
        if self.filled == (1 << PAGE) - 1:
            if value == 0xF0:
                self._reset()
            elif address - offset == self.base and offset == PAGE - 1:
                self._store(write_enable)
            return
        # HYPOTHESIS: the first byte chooses the block, and bytes for another are lost
        if self.base < 0:
            self.base = address - offset
        if address - offset == self.base:
            self.block[offset] = value
            self.filled |= 1 << offset

    def _store(self, write_enable: bool) -> None:
        if self.hidden_target:
            target, base, locked = self.hidden, self.base % HIDDEN_SIZE, not write_enable
        else:
            target, base = self.data, self.base
            locked = self._locked(base // SECTOR, write_enable)
        if not locked:
            for i, value in enumerate(self.block):
                target[base + i] &= value
        self.mode = STATUS


#: what follows the RAM in a save: a tag, the lasting protection, the hidden bytes, the flash. This
#: repository's own layout, not another emulator's.
MBC6_TAG = b"MBC6\x01\0\0\0"
MBC6_TRAILER = len(MBC6_TAG) + 1 + HIDDEN_SIZE + FLASH_SIZE


class MBC6(Cartridge):
    """MBC6 (DOC unless marked).

    $4000-$5FFF (A) and $6000-$7FFF (B) are 8 KiB windows, each on any bank of the ROM or of the
    flash; $A000-$AFFF (A) and $B000-$BFFF (B) are 4 KiB windows, each on one of 8 RAM banks.
    Registers: $0000 RAM enable, $0400 and $0800 RAM banks A and B, $0C00 flash enable (bit 0),
    $1000 the flash's write enable (bit 0), $2000 and $3000 ROM/flash banks A and B, $2800 and
    $3800 ROM (0) or flash (8).

    THREAD: a ROM bank with bit 7 set "seems to" read nothing, $FF here; the game also writes $C6
    to $2800 and $3800, nobody knows why.
    HYPOTHESIS: only bit 3 of $2800 and $3800 counts, so $C6 is the ROM; $1000 answers up to $1FFF;
    a flash that is not enabled reads $FF; power-on shows banks 2 and 3, as another cartridge
    does. THREAD also has $1000 guard the flash enable at $0C00; Pan Docs, written later, does not
    say so, and it is not done.
    """

    _FIELDS = (
        "ram_enabled", "ram_a", "ram_b", "flash_enabled", "write_enable", "bank_a", "bank_b",
        "flash_a", "flash_b",
    )  # fmt: skip

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x2000) - 1
        self.ram_enabled = False
        self.ram_a = self.ram_b = 0
        self.flash_enabled = False
        self.write_enable = False
        self.bank_a, self.bank_b = 2, 3
        self.flash_a = self.flash_b = False
        self.flash = Flash()

    def _window(self, address: int) -> tuple[int, bool]:
        """The bank and whether it is the flash's, for $4000-$7FFF."""
        return (self.bank_a, self.flash_a) if address < 0x6000 else (self.bank_b, self.flash_b)

    def _ram_offset(self, address: int) -> int:
        bank = self.ram_a if address < 0xB000 else self.ram_b
        return (bank << 12 | address & 0x0FFF) % len(self.ram)

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            bank, flash = self._window(address)
            if flash:
                if self.flash_enabled:
                    return self.flash.read((bank & 0x7F) << 13 | address & 0x1FFF)
                return 0xFF
            if bank & 0x80:
                return 0xFF
            return self.rom[(bank & self.rom_mask) << 13 | address & 0x1FFF]
        if 0xA000 <= address < 0xC000:
            if self.ram_enabled and self.ram:
                return self.ram[self._ram_offset(address)]
            return 0xFF
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address < 0x0400:
            self.ram_enabled = value & 0x0F == 0x0A
        elif address < 0x0800:
            self.ram_a = value & 0x07
        elif address < 0x0C00:
            self.ram_b = value & 0x07
        elif address < 0x1000:
            self.flash_enabled = bool(value & 1)
        elif address < 0x2000:
            self.write_enable = bool(value & 1)
        elif address < 0x2800:
            self.bank_a = value
        elif address < 0x3000:
            self.flash_a = bool(value & 0x08)
        elif address < 0x3800:
            self.bank_b = value
        elif address < 0x4000:
            self.flash_b = bool(value & 0x08)
        elif address < 0x8000:
            bank, flash = self._window(address)
            if flash and self.flash_enabled:
                self.flash.write((bank & 0x7F) << 13 | address & 0x1FFF, value, self.write_enable)
        elif 0xA000 <= address < 0xC000 and self.ram_enabled and self.ram:
            self.ram[self._ram_offset(address)] = value

    # ----- persistence --------------------------------------------------------------------

    def save_ram(self) -> bytes | None:
        """The RAM; and, once the flash is not blank, all of it after the RAM (``MBC6_TAG``)."""
        flash = self.flash
        blank = b"\xff" * FLASH_SIZE, b"\xff" * HIDDEN_SIZE, False
        if (flash.data, flash.hidden, flash.protected) == blank:
            return bytes(self.ram)
        lasting = bytes((flash.protected,)) + flash.hidden + flash.data
        return bytes(self.ram) + MBC6_TAG + lasting

    def load_ram(self, data: bytes) -> bool:
        """A save of this class, or bare RAM (the flash is then left as it is)."""
        size = len(self.ram)
        fits = super().load_ram(data[:size])
        trailer = data[size:]
        if len(trailer) == MBC6_TRAILER and trailer.startswith(MBC6_TAG):
            lasting = trailer[len(MBC6_TAG) :]
            self.flash.protected = bool(lasting[0])
            self.flash.hidden[:] = lasting[1 : 1 + HIDDEN_SIZE]
            self.flash.data[:] = lasting[1 + HIDDEN_SIZE :]
            return fits
        return fits and not trailer

    def _memories(self) -> tuple[bytearray, ...]:
        return self.ram, self.flash.block, self.flash.hidden, self.flash.data

    def _flash_fields(self) -> bytes:
        """The flash's registers; ``filled`` is 128 bits, so it is kept as two halves."""
        f = self.flash
        halves = f.filled.to_bytes(16, "little")
        return pack(f, Flash._FIELDS[:-1]) + halves

    def save_state(self) -> bytes:
        """The registers, the flash's registers, then the memories."""
        return pack(self, self._FIELDS) + self._flash_fields() + b"".join(self._memories())

    def load_state(self, data: bytes) -> None:
        fields = (len(self._FIELDS) + len(Flash._FIELDS) - 1) * FIELD + 16
        if len(data) != fields + sum(map(len, self._memories())):
            raise ValueError("not a state of this MBC6 cartridge")
        data = unpack(self.flash, Flash._FIELDS[:-1], unpack(self, self._FIELDS, data))
        self.flash.filled = int.from_bytes(data[:16], "little")
        data = data[16:]
        for memory in self._memories():
            memory[:] = data[: len(memory)]
            data = data[len(memory) :]
