<!-- SPDX-License-Identifier: MIT -->
# The Mega Duck row (`megaduck`)

The Welback Mega Duck / Cougar Boy (1993) as a machine row of this board, built 2026-12-02 from
megaduck-python's Phase 0 (`4a1cb7c`: research, census, MAME recipe and brief; no code there).
The research behind every fact is in that repository; this file is what the row does, on what
evidence, and how it was judged.

```python
from gameboy_python import MegaDuck, load_megaduck_cartridge
gb = MegaDuck(load_megaduck_cartridge(rom))          # mapper from DUCK_CARTS by SHA-1
gb = MegaDuck(load_megaduck_cartridge(rom, mapper="md2"), seed=1)   # unknown image; seeded RAM
```

`python -m gameboy_python play "Vex (World).zip"` picks the row for any image in the table.

## Shape

Every known difference between a Duck and a DMG is wiring: the picture and sound registers at
other addresses, six registers with their data lines in another order, a headerless cartridge with
its own bank latch, no boot ROM. So:

- `machines.py`: `MACHINES["megaduck"]` (`MEGADUCK`): the DMG-CPU B quirk flags, `boot_rom=None`,
  `io_map="megaduck"`, `certified=False`.
- `megaduck.py`: `MegaDuck(GameBoy)` overrides `_io_read` / `_io_write` (translate the address and
  the data, then call the DMG's own) and `_skip_boot` (power-on). Nothing in the DMG path changed;
  `GameBoy` refuses a row whose `io_map` it does not decode, so a Duck game cannot run against
  the DMG's addresses by mistake. A subclass rather than a flag in `_io_read`: the DMG rows pay
  nothing, and no speed measurement was needed to keep it (handoff brief decision 1's condition).
- `cartridge/megaduck.py`: `Flat`, `MD1`, `MD2`, `DUCK_CARTS`, `load_megaduck_cartridge`.

## Evidence, per behaviour

"MDI" is bbbbbr's megaduck-info (CC0-1.0, git `555c6fe`), checked against bbbbbr's Mega Duck
`hardware.inc` by megaduck-python; "SR" is Sean Riddle's "Mega Duck Cart Dumping" page.

| Behaviour | In the row | Evidence |
| --- | --- | --- |
| Register addresses (12 picture, 21 sound) | `DUCK_TO_DMG` | DOC (MDI's tables; hardware.inc agrees); OBSERVED: every address MAME's runs of two games write is one of them |
| P1, SB, SC, timer, IF, wave RAM, HRAM, IE unchanged | identity entries | DOC (MDI "Serial Link Port"; hardware.inc's unconditional constants) |
| LCDC bit order | `LCDC_DUCK_TO_DMG` | DOC (MDI "Graphics Register Bit Flag Changes") |
| NR12, NR22, NR42, NR43 nybble swap; NR32 volume code | `swap_nybbles`, `nr32_volume` | DOC (MDI "Sound Register Value/Data Changes") |
| Reads come back through the same permutations | `to_duck` | HYPOTHESIS (U5): MDI says "the value to write (or the value read)", nothing measured |
| STAT and the other PPU registers keep the DMG's bit layouts | passed unchanged | HYPOTHESIS (U4): no source lists them as changed |
| The holes (`$FF03`, `$FF08-$FF0E`, `$FF1C-$FF1F`, `$FF26`, `$FF2F`, `$FF47-$FF7F`) read `$FF`, ignore writes; `$E000-$FDFF` echoes WRAM | `UNMAPPED_READ`; the DMG's echo | HYPOTHESIS (U6). Puppet Knight writes `$FF60` once; MAME and the row both carry on identically |
| The SoC behaves as a DMG-CPU B behind the wiring (CPU, PPU, APU, timer, OAM bug) | DMG-B flags | HYPOTHESIS (U1): no test ROM run on a unit; MDI's porting notes and MAME's DMG devices (OBSERVED, its device list) |
| No boot ROM; entry at `$0000` | `boot_rom=None`, PC 0 | DOC (MDI "System ROMs", "Programming"); the 25 images all jump from `$0000` (census) |
| Power-on: registers and RAM zero by default, a seeded uniform fill on request | `seed=` | HYPOTHESIS (U7): MDI reports "random ... with some affinity toward 0xFFFF / 0x0000" (OBSERVED by its contributors). SP 0 as MAME starts it (OBSERVED). The PPU, APU and counter phase are this board's power-on state for the DMG (HYPOTHESIS U1) |
| Interrupt vectors as the DMG's | unchanged | the 25 games' handlers (census; TEST ROM in the weak sense) |
| Mapper chosen by SHA-1 table or `mapper=` | `DUCK_CARTS` | census (static store search, agreeing with MDI's per-game list) |
| MD1: `$B000`, D0, 32 KB banks, reset to 0 | `MD1` | DOC (MDI "MD1"); SR traced the latch (D0, /RESET clears; MEASURED on an unpopulated board). Decoded at exactly `$B000`; SR's wider decode (any write with A14 = 0) is C1, untested |
| MD2: `$0001`, 3 bits, 16 KB at `$4000`, `$0000-$3FFF` bank 0 | `MD2` | DOC (MDI "MD2") |
| MD2: a write of 0 selects bank 1; bank 1 at power-on | `MD2` | HYPOTHESIS (U9): SR's line comes from MESS's source (tier 5) |

MAME's Game Boy and Mega Duck source files were not read. Aubrey ruled on 2026-11-26 that MAME's
BSD-3 files may be read for facts (emulator-lineage `sources.md` `8072e82`), but MAME's Game Boy
files may carry furrtek's lineage, so they are treated as set aside until their provenance is
checked (provenance.md "Author respect"). Gameboy_MiSTer is treated the same, and was not opened.
Only MAME's outputs (its trace logs and snapshots) were used.

## Judged (rungs of megaduck-python's ladder, run here)

Counts and commits are in [status.md](status.md). In short, at `b7bca77`:

- **Rungs 1 and 2, the decode and the mappers:** unit tests per register, per LCDC bit, per
  converted register (write and read), the holes, the identity on the DMG rows, MD1 and MD2 at
  the cartridge and through the board, an unknown image refused without `mapper=`.
- **Rungs 0 and 2, the 25 No-Intro images:** every one boots to its title by frame 900 (Ant
  Soldiers and Beast Fighter play an intro and show the title after START, pressed at frame
  600). The pictures were looked at, all 25, on 2026-12-02; the test itself checks a lit,
  non-blank screen and the table's mapper.
- **Rung 3, MAME 0.285 lockstep (a detector):** Armour Force (MD2), MAME's 3-second run of
  2026-11-26 (`1,119,253` instructions): PC, SP and T-cycle count agree on every line, the
  1,456 writes (I/O, HRAM, IE, bank) agree in order, data and instruction. Puppet Knight (MD1),
  a 12-second run made 2026-12-02 with a `$B000` tap added: 4,440,869 instructions and 4,960
  writes, all agreeing, including its 306 sound-register writes (the MD1 sound trace).
- **Rung 4, pictures against MAME (a detector):** Puppet Knight's last frame equals MAME's
  snapshot pixel for pixel; Armour Force's differs in 316 of 23,040 pixels (MAME snaps mid-frame
  during a fade, the board shows its last whole frame).
- **Rung 6, seeded faults:** LCDC's Duck bits 6 and 0 swapped, LY and LYC's addresses swapped,
  MD2's 0 selecting bank 0, NR32 passed unconverted: each caught by `tests/test_megaduck.py`. The
  MAME lockstep on Armour Force catches neither of the first two (the game writes LCDC with both
  bits set and never reads LY in its first 3 seconds): it is a CPU-flow detector, not a decode
  judge.

What MAME agreement means: two DMG models agree on the Duck's wiring. It says nothing about
whether the Duck is a DMG (U1): MAME runs its own DMG devices behind the map.

Not run: rung 5 (Duck-linked test ROMs; none exist yet), MAME audio samples against the board's
(only the register writes were compared), the laptops (decision 5).

## Open (megaduck-python's U and C numbers)

- U1, U4, U5, U6: the probes D1-D3 of the family's probe queue (not public), for the day a Duck and a flash
  cart exist (no unit on hand).
- U2 the crystal (4,194,304 Hz assumed, as MAME); U7 power-on contents; U9 MD2's 0; C1 MD1's
  decode width; C3 MAME's `fixedbank` flag (its source unread).
- The laptop row (Super Quique system ROM, MD0, the serial peripherals): decision 5, later.
- Rust tiers: the row reaches gameboy-rust and -fast by the normal lockstep carry-down, not yet.
