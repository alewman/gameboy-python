#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run a Duck cartridge on the ``megaduck`` row beside a MAME 0.285 ``megaduck`` run and report
where they part.

    python scripts/megaduck_mame_compare.py ERROR_LOG ROM_ZIP [--snap PNG] [--limit N]

``ERROR_LOG`` is the ``error.log`` megaduck-python's ``scripts/mame_trace.py`` leaves (``4a1cb7c``,
docs/mame-oracle.md): per instruction ``PC SP totalcycles`` (MAME's debugger cannot log the other
registers on this CPU), and ``[luaengine] IOW addr data`` / ``BANKW addr data`` for every CPU write
to $FF00-$FFFF and $0000-$7FFF, logged after the instruction that made it. ``--snap`` is the PNG
MAME saved at the end of the run (``snap/megaduck/0000.png``). Nothing of MAME's source was read:
its outputs only.

MAME is a detector, not a judge (docs/validation.md): it runs its own DMG devices behind the Duck's
map, so agreement shows two DMG models agreeing, not that the Duck is a DMG (megaduck-python U1).
The report:

1. lockstep: PC and SP per instruction until the first difference, with the T-cycle offset between
   the two (``board t - MAME totalcycles``) and the first instruction where that offset moves;
2. the writes (I/O, HRAM, IE and bank registers) in order, up to that point: the first that differ;
3. free run to MAME's last cycle count: instructions, writes per address, bank writes, and the
   final picture against MAME's snapshot (shades by brightness rank; a detector, the frames
   are sampled at different moments of the LCD's frame).

Exit 0 when PC, SP, the T-cycle offset and the writes agree over every line of MAME's log (or
PC and SP over ``--require`` instructions, when given).
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from array import array
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gameboy_python import MegaDuck, load_megaduck_cartridge  # noqa: E402
from tests.pngread import read_rgb888  # noqa: E402


def read_log(path: Path, limit: int):
    """MAME's error.log -> (pc, sp, cycles arrays; writes as (instruction index, address, data))."""
    pcs, sps, cycles = array("H"), array("H"), array("Q")
    writes: list[tuple[int, int, int]] = []
    with path.open("rb") as stream:
        for raw in stream:
            fields = raw.split()
            if not fields:
                continue
            if fields[0] == b"[luaengine]" and len(fields) == 4 and fields[1] in (b"IOW", b"BANKW"):
                writes.append((len(pcs) - 1, int(fields[2], 16), int(fields[3], 16)))
                continue
            if len(fields) != 3 or fields[0].startswith(b"["):
                continue
            try:
                pc, sp, t = int(fields[0], 16), int(fields[1], 16), int(fields[2])
            except ValueError:
                continue
            if len(pcs) >= limit:
                break
            pcs.append(pc)
            sps.append(sp)
            cycles.append(t)
    return pcs, sps, cycles, writes


class Recorder(MegaDuck):
    """The Duck row with its CPU writes to the ranges MAME taps recorded."""

    def __init__(self, cartridge) -> None:
        self.index = 0
        self.writes: list[tuple[int, int, int]] = []
        super().__init__(cartridge)

    def _write(self, address: int, value: int) -> None:
        if address >= 0xFF00 or address < 0x8000 or address == 0xB000:
            self.writes.append((self.index, address, value))
        super()._write(address, value)


def shades_by_rank(pixels: list[int]) -> bytes:
    """Four colours -> shades 0 (lightest) to 3 by brightness."""

    def light(p: int) -> int:
        return ((p >> 16) & 255) * 3 + ((p >> 8) & 255) * 6 + (p & 255)

    order = sorted(set(pixels), key=light, reverse=True)
    rank = {colour: min(i, 3) for i, colour in enumerate(order)}
    return bytes(rank[p] for p in pixels)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("rom", type=Path, help="the cartridge zip (read in place) or image")
    parser.add_argument("--snap", type=Path, help="MAME's end-of-run snapshot PNG")
    parser.add_argument("--limit", type=int, default=10_000_000)
    parser.add_argument(
        "--require", type=int, default=0, help="exit 0 if PC and SP agree this far (default: all)"
    )
    args = parser.parse_args()

    if args.rom.suffix.lower() == ".zip":
        with zipfile.ZipFile(args.rom) as archive:
            rom = archive.read(archive.infolist()[0])
    else:
        rom = args.rom.read_bytes()
    pcs, sps, cycles, mame_writes = read_log(args.log, args.limit)
    print(f"MAME: {len(pcs):,} instructions, {cycles[-1]:,} T-cycles, {len(mame_writes):,} writes")

    gb = Recorder(load_megaduck_cartridge(rom))
    cpu = gb.cpu
    offset0 = gb.t - cycles[0]
    moved = moved_to = None
    agreed = len(pcs)
    dispatches = 0
    for i in range(len(pcs)):
        gb.index = i
        if cpu.ime and cpu.interrupt_pending:
            # MAME logs no line for the boundary where it takes an interrupt: its next line is
            # the vector's first instruction. The board's dispatch is a step of its own.
            cpu.step()
            dispatches += 1
        if cpu.pc != pcs[i] or cpu.sp != sps[i]:
            agreed = i
            break
        if moved is None and gb.t - cycles[i] != offset0:
            moved, moved_to = i, gb.t - cycles[i]
        cpu.step()
    print(
        f"\n1. lockstep: PC and SP agree over {agreed:,} instructions "
        f"({dispatches:,} interrupt dispatches)",
        end="",
    )
    if agreed < len(pcs):
        i = agreed
        print(f"; first difference at instruction {i:,} (MAME t={cycles[i]:,})")
        print(f"   board PC {cpu.pc:04X} SP {cpu.sp:04X} t={gb.t:,}")
        print(f"   MAME  PC {pcs[i]:04X} SP {sps[i]:04X}")
        print("   MAME's previous PCs:", " ".join(f"{p:04X}" for p in pcs[max(0, i - 8) : i]))
    else:
        print(" (all of MAME's)")
    if moved is None:
        print(f"   T-cycle offset constant ({offset0}) over the agreeing stretch")
    else:
        print(
            f"   T-cycle offset first moves at instruction {moved:,} (PC {pcs[moved]:04X}, "
            f"MAME t={cycles[moved]:,}): {offset0} -> {moved_to}"
        )

    ours = [w for w in gb.writes if w[0] < agreed]
    theirs = [w for w in mame_writes if w[0] < agreed]
    first = next(
        (k for k, (a, b) in enumerate(zip(ours, theirs, strict=False)) if a != b),
        None if len(ours) == len(theirs) else min(len(ours), len(theirs)),
    )
    print(f"\n2. writes up to there: board {len(ours):,}, MAME {len(theirs):,}", end="")
    if first is None:
        print(": identical (address, data, instruction)")
    else:
        print(f"; first difference at write {first:,}")
        print("   board", ours[first : first + 3])
        print("   MAME ", theirs[first : first + 3])

    end = cycles[-1]
    while gb.t < end:
        cpu.step()
    print(f"\n3. free run to MAME's last line, t={end:,}:")
    board_count = Counter(a for _i, a, _v in gb.writes if a >= 0xFF00 and not 0xFF80 <= a < 0xFFFF)
    mame_count = Counter(a for _i, a, _v in mame_writes if a >= 0xFF00 and not 0xFF80 <= a < 0xFFFF)
    print("   I/O writes per address (board / MAME):")
    for address in sorted(set(board_count) | set(mame_count)):
        mark = "" if board_count[address] == mame_count[address] else "   <- differs"
        print(f"     {address:04X}: {board_count[address]:6,} / {mame_count[address]:6,}{mark}")
    board_banks = Counter((a, v) for _i, a, v in gb.writes if a < 0xFF00)
    mame_banks = Counter((a, v) for _i, a, v in mame_writes if a < 0xFF00)

    def banks(counts: Counter) -> str:
        return ", ".join(f"${a:04X}={v:X} x{n}" for (a, v), n in sorted(counts.items()))

    print(f"   bank writes: board {banks(board_banks)}; MAME {banks(mame_banks)}")
    if args.snap:
        pixels, width, height = read_rgb888(args.snap)
        theirs_frame = shades_by_rank(pixels)
        same = sum(1 for a, b in zip(gb.ppu.frame, theirs_frame, strict=False) if a == b)
        print(
            f"   picture: {same:,} of {width * height:,} pixels equal to MAME's snapshot "
            f"(board LCDC {gb.ppu.lcdc:02X}, {gb.ppu.frames} frames)"
        )
    whole = agreed == len(pcs) and moved is None and first is None
    print("\nverdict:", "agree" if whole else "differ", "(PC, SP, T-cycles and writes, every line)")
    return 0 if whole or (args.require and agreed >= args.require) else 1


if __name__ == "__main__":
    sys.exit(main())
