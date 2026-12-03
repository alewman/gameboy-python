# Documents

Read in this order. The gates, their commands and today's counts are in [status.md](status.md);
the results' history is in [validation.md](validation.md); start-here, timing,
cartridge and undocumented-behavior are the hardware reference gathered before the board was
written (2026-10-05) and kept up as the board corrected them; handoff-brief is history.

| Document | What it holds |
| --- | --- |
| [status.md](status.md) | Every gate (rung): its command, its count, the commit and date it was measured; the core pins; what is open |
| [start-here.md](start-here.md) | The models as data and why DMG-CPU B; clocks; the memory map and which bus each range is on; I/O registers; interrupts, timer, joypad, serial; the PPU programming model, modes and output format; the APU; boot ROMs and the measured open replacements; a suggested module shape |
| [timing.md](timing.md) | The M-cycle callback design and where in the M-cycle things land; the system counter and every timer quirk; when each IF bit rises; the PPU dot schedule and Mooneye's measured consequences; OAM DMA; the OAM corruption bug; the APU on the clock; CGB double speed |
| [cartridge.md](cartridge.md) | Why MBCs live here; the connector and the proposed protocol; the header; MBC coverage measured over the local No-Intro sets; per-MBC registers and judges; save data |
| [undocumented-behavior.md](undocumented-behavior.md) | Fifteen DMG quirks with their judges, the DMG revision table, contradictions C1–C10, open items |
| [validation.md](validation.md) | Every oracle by tier with pins and provenance quotes; the result protocols; the die-level models (dmg-sim and GateBoy, set aside 2026-11-26); SameBoy and MAME measured as detectors; what is not available; local romsets |
| [provenance.md](provenance.md) | "Author respect" (2026-11-26): what furrtek's lineage (dmg-schematics, gbdoc, dmg-sim, GateBoy) was used for, what backs each fact now, what needs new evidence; the Pan Docs page-by-page check (2026-12-02) |
| [sgb.md](sgb.md) | The HLE Super Game Boy (`sgb.py`): structure, state, each command, the picture, what it was validated against, open items |
| [megaduck.md](megaduck.md) | The Mega Duck row (2026-12-02): its shape, each fact with its evidence, how it was judged (the 25 titles, MAME lockstep, seeded faults), what is open |
| [mame-oracle.md](mame-oracle.md) | The verified MAME 0.285 recipe for `gameboy`, its output, six traps, and its measured score |
| [handoff-brief.md](handoff-brief.md) | Historical (2026-10-05): the brief the board was built from: decisions, what the board needs from sm83-python, seven milestones with acceptance tests, constraints |

## Findings made while gathering (2026-10-05)

These came out of running the tools and checking the sources against each
other, not out of any single document:

1. **A complete DMG-CPU B including the SM83 runs here from the die.** (Withdrawn
   2026-11-26: dmg-sim simulates schematics derived from furrtek's, and is set aside for his
   wishes; [provenance.md](provenance.md) "Author respect".)
   msinger's dmg-sim (SystemVerilog generated from the corrected schematics,
   with transistor-derived delays fitted to measurements on a real DMG-CPU B)
   compiles with Icarus Verilog built from source in under a minute and ran
   Mooneye `bits/mem_oam` (0.4 emulated seconds) in 29 minutes, matching its
   expected picture byte for byte. It is the die-level
   judge for anything a short test ROM can show, CPU included, which GateBoy
   (CPU guessed) cannot be.
2. **The hardware-captured DMG suites were captured on a DMG-CPU C (blob),**
   not on the B that the (now set-aside) die models describe: Gambatte (`dmg08`),
   GBMicrotest and c-sp's blargg/AGE runs all name the DMG-CPU-08 board.
   Mealybug already shows two B/blob picture differences.
3. **SameBoy's open DMG boot ROM fails three Mooneye boot-state tests**
   (`boot_div`, `boot_hwio`, `boot_sclk_align`) on SameBoy itself; the real
   boot ROM passes all four (and so did dmg-sim's `quickboot.bin`, no longer used). The test harness must
   not boot with SameBoy's ROM.
4. **SameBoy passes all 66 Mooneye acceptance tests that apply to DMG-B,
   all blargg DMG suites, and 476 of 513 GBMicrotest ROMs** through a 230-line
   ctypes driver; **MAME 0.285 passes 58 of the 66**, fails `dmg_sound` and has
   no OAM bug, but its CPU trace is sound (`cpu_instrs` passes).
5. **Gambatte's results are in its file names** (`_dmg08_out3`,
   `_cgb04c_outFF`, `_outaudio1`), 1,747 for DMG and 3,154 for CGB, and its
   `hwtests/` hold hardware memory dumps; its upstream repository has gone
   private, so it is pinned through the `gambatte-core` fork.
6. **Mealybug's expected pictures are emulator screenshots checked against
   blurry photos**, not photographs: tier 2.
7. **Five MBC families run 98.9 % of licensed cartridges** (MBC1 45.8 %, MBC5
   45.2 %, ROM-only 3.0 %, MBC2 3.0 %, MBC3 1.9 %); 8 MBC1 multicarts and 2
   MMM01 carts lie in their headers and are found by GBCTR's and Pan Docs'
   heuristics, which agree with MAME's software list.
8. **SameSuite's APU tests are CGB tests**: only two pass on a DMG; the DMG
   APU's judges are blargg `dmg_sound` and the die model (the die model set aside
   2026-11-26: blargg `dmg_sound` is the judge).
9. **MAME's `PC` at a frame boundary is sometimes one past the instruction**
   (the SM83's fetch overlap), so test-result detection must look on both
   sides.
