# SPDX-License-Identifier: MIT
"""Mega Duck cartridges: no header, the program at $0000, and two bank latches (MD1, MD2).

Facts from megaduck-info (bbbbbr, CC0-1.0, git ``555c6fe``; "MDI" below) section "MBCs / Bank
Switching", Sean Riddle's "Mega Duck Cart Dumping" (SR: a board traced by hand), and
megaduck-python's census (``4a1cb7c``, docs/census.md: the 25 No-Intro images read in place). MAME's
Mega Duck cartridge files stay unread (megaduck-python decision 6). Every choice below is a
provisional default (megaduck-python's handoff brief, decisions taken 2026-12-02).

A Duck image carries nothing the board can read its mapper from (MDI: no logo, header or
checksum; census: none of the 25 has the Game Boy logo). So the mapper comes from ``DUCK_CARTS``
(SHA-1 of the image -> mapper, the census's 25) or from an explicit ``mapper=`` (decision 3).
Emulating MD1 and MD2 at once, as some emulators do (MDI "Implementation in emulators"), is not
done: no single cartridge holds both latches.

This module imports nothing from the rest of the board (tests/test_import_boundaries.py).
"""

from __future__ import annotations

import hashlib

from gameboy_python.cartridge.header import Header
from gameboy_python.cartridge.mbc import Cartridge

#: SHA-1 of a No-Intro "Welback - Mega Duck" image -> its mapper. megaduck-python census
#: (tests/detectors/census-2026-11-26.txt): flat for the nine 32 KB images (no bank-register
#: store found); "md1" where ``LD ($B000),A`` is found and no ``$0001`` store; "md2" where
#: ``LD ($0001),A`` is found. The static search agrees with MDI's per-game list wherever MDI
#: names the game (DOC + the games' own code: TEST ROM in the weak sense, they ran on units).
#: Each one boots to its title on this board under the mapper given here
#: (tests/test_megaduck.py).
DUCK_CARTS: dict[str, tuple[str, str]] = {
    "b2b54faa87996d614941630c7f098431bf699b58": ("md2", "2nd Space (World)"),
    "52f087a0156c1ef42e03427b405911f5be423b16": ("md2", "Ant Soldiers (World)"),
    "4f3022126f33964e0fb5505fa0caeaa13b995309": ("flat", "Arctic Zone (World)"),
    "aa2c3774eb48df0854d4b61997653f79a810f4cc": ("md2", "Armour Force (World)"),
    "9ff96b40e8636fad37b1b95f83f3a9584f3dfe3e": ("md2", "Beast Fighter (World)"),
    "3d62acc2db46bb7b6a2909d640dec6ce095aeec3": ("md2", "Black Forest Tale (World)"),
    "ba17489d8b753d51bed183459b3de5167e514c65": ("flat", "Bomb Disposer (World)"),
    "3496ef24a27bbf4050783e090344b0e3275ee862": ("md2", "Captain Knick Knack (World)"),
    "fb4ba6c9823808c2705f597294b784837342cbcb": ("md2", "Commin 5 in 1 (World)"),
    "b0ddee2de1032fc21c379ada1c891543aa130860": ("md2", "Duck Adventures (World)"),
    "5c765a8c5875b237a1af8f7766ca3f0defb9ce10": ("flat", "Magic Maze (World)"),
    "6eefbf8742eba1279f943c321b5d55e45a727a67": ("md2", "Magical Tower (World)"),
    "2a1c5bea602ab27ecf680c88cfe9884186b61438": ("md2", "Mega Duck 4 in 1 (World)"),
    "13d8882371823e5dfb74191ef0addafc43aa1de4": ("flat", "Pile Wonder (World) (Alt)"),
    "69222a0c5c3920d0784d0e58c3407b74c1b2bfe8": ("flat", "Pile Wonder (World)"),
    "4849cd6f881b5b78e1d3a08edb727e79c77f9d39": ("md1", "Puppet Knight (World)"),
    "f1a9a8365f1b78057ed5cc647fd68efafc0c49e8": ("md2", "Railway (World)"),
    "c76a57047f0f72252cddd7974a3b694392753469": ("md2", "Snake Roy (World)"),
    "9b7d69f9b0a44eeaa36971aabec553ebd3bfdc0e": ("flat", "Street Rider (World)"),
    "022d7e635ea64c6a525db5d31c30a7d8636f4c18": ("md1", "Suleiman's Treasure (World)"),
    "9b050e41b9aa18dbf5c043f19b7c945c89811cc1": ("flat", "The Brick Wall (World)"),
    "946e1fc387b4eb9114d82cd4471ea9064c3497ce": ("flat", "Trap Turn (World)"),
    "b750a4c303342e302e5c20556b5e1761deac7c99": ("flat", "Vex (World)"),
    "81d7c74f2f029a8b15c3d4fcb8567870b387c60d": ("md2", "Worm Visitor (World)"),
    "5a9615ace92ea7ad96a02c73dc99ebdd01cefb94": ("md2", "Zipball (World)"),
}

#: MD1's bank register (MDI "MD1": "ROM Bank Register: 0xB000"). The latch is decoded at exactly
#: this address: SR's traced (unpopulated) latch takes any write with A14 = 0, a wider decode kept
#: as a HYPOTHESIS to test with a write elsewhere (megaduck-python C1); no game in the census writes
#: one, so the two decodes cannot be told apart by the 25 games.
MD1_REGISTER = 0xB000
#: MD2's bank register (MDI "MD2": "ROM Bank Register: 0x0001, Write 1 - 3 or 1 - 7")
MD2_REGISTER = 0x0001
#: MD2's latch width: three bits (MDI: banks "1-3 or 1-7", 128 KB at most among the 25)
MD2_BITS = 0x07


def duck_header(title: str = "") -> Header:
    """The header a Duck cartridge does not have: the board needs one, so it is all zeros (no RAM,
    no battery, no CGB or SGB flag). Reading the Game Boy header bytes of a Duck image would give
    noise (an image's $0149 could ask for RAM that does not exist)."""
    return Header(
        title=title,
        cartridge_type=0,
        board="megaduck",
        rom_banks=0,
        ram_bytes=0,
        has_battery=False,
        has_timer=False,
        has_rumble=False,
        cgb_flag=0,
        sgb_flag=0,
        header_checksum=0,
        checksum_ok=False,
        logo_ok=False,
    )


class Flat(Cartridge):
    """32 KB and no latch (MDI "No MBC"): the base cartridge with a Duck header. Writes to the ROM
    space do nothing; $A000-$BFFF is open bus (no RAM: MDI)."""

    mapper = "flat"


class MD1(Cartridge):
    """MD1: a write to $B000 latches D0, which swaps the whole $0000-$7FFF between two 32 KB banks
    (MDI "MD1": "Write 0 - 1, switches full 32K ROM region"; SR: the latch takes D0 only).

    The latch starts at 0 (SR: the traced latch's /CLR is /RESET, "Reset would clear the bank to
    0": MEASURED wiring of an unpopulated board; HYPOTHESIS that populated MD1 boards are wired so).
    """

    mapper = "md1"

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x8000) - 1
        self.bank = 0

    def read(self, address: int, t: int) -> int | None:
        if address < 0x8000:
            return self.rom[(self.bank << 15) | address]
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address == MD1_REGISTER:
            self.bank = value & 1 & self.rom_mask


class MD2(Cartridge):
    """MD2: a write to $0001 selects the 16 KB bank at $4000-$7FFF; $0000-$3FFF stays bank 0 (MDI
    "MD2").

    A write of 0 selects bank 1 (SR: "Writing 0 or 1 to $0001 selects banks 0 and 1", taken from
    MESS's source, so tier 5: HYPOTHESIS, megaduck-python U9; MDI lists 1-7 only). The latch starts
    at 0, so bank 1 is mapped at power-on (SR's /RESET clear, as for MD1; HYPOTHESIS).
    """

    mapper = "md2"

    def __init__(self, rom: bytes, header: Header) -> None:
        super().__init__(rom, header)
        self.rom_mask = max(1, len(self.rom) // 0x4000) - 1
        self.bank = 1

    def read(self, address: int, t: int) -> int | None:
        if address < 0x4000:
            return self.rom[address]
        if address < 0x8000:
            return self.rom[((self.bank & self.rom_mask) << 14) | (address & 0x3FFF)]
        return None

    def write(self, address: int, value: int, t: int) -> None:
        if address == MD2_REGISTER:
            self.bank = (value & MD2_BITS) or 1


MAPPERS: dict[str, type[Cartridge]] = {"flat": Flat, "md1": MD1, "md2": MD2}


def load_megaduck_cartridge(rom: bytes, mapper: str | None = None) -> Cartridge:
    """Build a Duck cartridge: the mapper named, else the one ``DUCK_CARTS`` gives the image's
    SHA-1. An image not in the table needs ``mapper=`` ("flat", "md1" or "md2")."""
    digest = hashlib.sha1(rom).hexdigest()
    known = DUCK_CARTS.get(digest)
    if mapper is None:
        if known is None:
            raise ValueError(
                f"Mega Duck image {digest} is not in DUCK_CARTS: pass mapper= one of "
                f"{', '.join(sorted(MAPPERS))}"
            )
        mapper = known[0]
    if mapper not in MAPPERS:
        names = ", ".join(sorted(MAPPERS))
        raise ValueError(f"unknown Mega Duck mapper {mapper!r}: one of {names}")
    return MAPPERS[mapper](rom, duck_header(known[1] if known else ""))


__all__ = [
    "DUCK_CARTS",
    "MAPPERS",
    "MD1",
    "MD2",
    "Flat",
    "duck_header",
    "load_megaduck_cartridge",
]
