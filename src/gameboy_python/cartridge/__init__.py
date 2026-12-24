# SPDX-License-Identifier: MIT
"""Cartridges: the connector protocol, the header, and the memory bank controllers.

This package imports nothing from the rest of the board (tests/test_boundaries.py).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Protocol

from gameboy_python.cartridge.camera import PocketCamera
from gameboy_python.cartridge.header import Header, parse_header
from gameboy_python.cartridge.huc import HuC1, HuC3
from gameboy_python.cartridge.mbc import MBC1, MBC2, MBC3, MBC5, MMM01, Cartridge
from gameboy_python.cartridge.mbc6 import MBC6
from gameboy_python.cartridge.mbc7 import MBC7
from gameboy_python.cartridge.megaduck import DUCK_CARTS, load_megaduck_cartridge
from gameboy_python.cartridge.tama5 import TAMA5


class CartridgeConnector(Protocol):
    """What the board calls on a cartridge (docs/cartridge.md "Proposed protocol")."""

    header: Header

    def read(self, address: int, t: int) -> int | None: ...
    def write(self, address: int, value: int, t: int) -> None: ...
    def tick_to(self, t: int) -> None: ...
    def set_phi(self, phi_t: int, t: int) -> None: ...
    def vin(self, t: int) -> int: ...
    def save_ram(self) -> bytes | None: ...


def _has_logo_at(rom: bytes, offset: int) -> bool:
    return rom[offset : offset + 16] == bytes.fromhex("CEED6666CC0D000B03730083000C000D")


def load_cartridge(rom: bytes, clock: Callable[[], float] | None = None) -> Cartridge:
    """Identify the board from the header and build it.

    Two boards cannot be told from the header alone and are found by the Nintendo logo
    (docs/cartridge.md "Measured coverage"): an 8 Mbit MBC1 image with the logo again at $40104 is
    a multicart (MBC1M wiring), and a ROM whose last 32 KiB hold a header with the logo and an MMM01
    type byte is an MMM01 compilation (its first game's header says something else). ``clock`` is
    the MBC3 timer's time source (wall time by default); a HuC3 counts the board's cycles.

    Mani's 4 in 1 cartridges name an MBC3 ($11) in the menu's header and are MMM01s all the same
    (Pan Docs M161.md: every one but the first). They are taken as such when the menu's header is
    whole and the first game's header says MBC1: a real MBC3 names itself in both.

    A HuC1 or HuC3 must have a good header checksum: their type bytes, $FF and $FE, are also what
    an image without a header (Sachen's multicarts, Pro Action Replay) shows by chance.
    """
    header = parse_header(rom)
    if len(rom) >= 0x8000 and _has_logo_at(rom, len(rom) - 0x8000 + 0x104):
        menu = parse_header(rom[-0x8000:])
        if menu.board == "mmm01":
            return MMM01(rom, menu)
        if menu.cartridge_type == 0x11 and menu.checksum_ok and header.board == "mbc1":
            return MMM01(rom, replace(menu, board="mmm01"))
    if header.board == "rom":
        return Cartridge(rom, header)
    if header.board == "mbc1":
        multicart = len(rom) == 0x100000 and _has_logo_at(rom, 0x40104)
        return MBC1(rom, header, multicart=multicart)
    if header.board == "mbc2":
        return MBC2(rom, header)
    if header.board == "mbc3":
        return MBC3(rom, header, clock)
    if header.board == "mbc5":
        return MBC5(rom, header)
    if header.board == "mbc6":
        return MBC6(rom, header)
    if header.board == "mbc7":
        return MBC7(rom, header)
    if header.board == "camera":
        return PocketCamera(rom, header)
    if header.board == "tama5":
        return TAMA5(rom, header)
    if header.board == "huc1" and header.checksum_ok:
        return HuC1(rom, header)
    if header.board == "huc3" and header.checksum_ok:
        return HuC3(rom, header)
    raise NotImplementedError(
        f"cartridge board {header.board!r} (type ${header.cartridge_type:02X})"
    )


__all__ = [
    "DUCK_CARTS",
    "MBC1",
    "MBC2",
    "MBC3",
    "MBC5",
    "MBC6",
    "MBC7",
    "MMM01",
    "TAMA5",
    "Cartridge",
    "CartridgeConnector",
    "Header",
    "HuC1",
    "HuC3",
    "PocketCamera",
    "load_cartridge",
    "load_megaduck_cartridge",
    "parse_header",
]
