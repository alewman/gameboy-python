<!-- SPDX-License-Identifier: MIT -->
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
| [compatibility.md](compatibility.md) | The library sweep of 2026-12-22: what every licensed dump boots to with nothing pressed, the comparison with SameBoy, the causes; [compatibility.tsv](compatibility.tsv) has one row a run |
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

## Moved from README.md on 2026-12-22

The four parts below were the README's "Status", "Machines", "Install and play" and
"References and tests" sections as they stood at `f8289fc`, moved here whole when the README
was shortened; only the link targets were changed to work from this folder, and one person's
name was replaced by "the owner". The current counts are in [status.md](status.md).

### Status (2026-12-02, re-measured on the repinned cores)

Judged against hardware-checked test ROMs, hardware captures and other emulators. The one die
model left in the chain is Gekkio's VHDL, behind sm83-python's rung 5; msinger's dmg-sim is set
aside ([provenance.md](provenance.md) "Author respect"). [validation.md](validation.md)
has every result, its oracle and its history; [status.md](status.md) has every gate with
its command, count and commit:

| Judge | Result |
| --- | --- |
| Gambatte's hardware verdicts, DMG-08 | 1,695 of 1,784 |
| Gambatte's hardware verdicts, CGB-04c (on the `cgb-c` machine) | 2,892 of 3,221 |
| Mealybug Tearoom, DMG pictures | 24 of 24 |
| Mealybug Tearoom, CPU CGB D pictures (`cgb`) | 20 of 21 |
| Mealybug Tearoom, CPU CGB C pictures (`cgb-c`) | 24 of 27 |
| Mooneye, blargg, SameSuite, dmg-acid2, cgb-acid2, cgb-acid-hell | pass |
| [GB Emulator Shootout](https://github.com/gbdev/GBEmulatorShootout) list | 257 of 258 |
| Licensed No-Intro dumps, picture for picture against SameBoy | most identical; the differences are listed and triaged in `tests/compat_differs*.txt` |

The picture is drawn by `pixels.py`, a translation of [docboy](https://github.com/Docheinstein/docboy)'s
pixel pipeline (MIT; notice in the module). It runs below real time on PyPy: speed is the job
of the Rust boards built from this one.

### Machines

`machines.py` holds one row per model and revision, each quirk with its source: DMG-CPU 0, A,
B (the reference) and C; MGB; SGB and SGB2 (the board exposes the line and joypad taps a Super
Game Boy needs; the family's SNES board embeds it); CPU CGB E (`cgb`, the reference Color revision) and
CPU CGB C (`cgb-c`, the revision Gambatte's captures match). Cartridges: ROM-only, MBC1 and its
multicarts, MBC2, MBC3 with the real-time clock, MBC30, MBC5 (with rumble) and MMM01, which
together cover 98.9 % of the licensed No-Intro dumps ([cartridge.md](cartridge.md)).

The **Mega Duck** (`megaduck`, 2026-12-02, provisional) is a row too: the DMG behind the Duck's
moved and re-wired registers, with no boot ROM and its MD1/MD2 cartridges chosen by SHA-1
(`gameboy_python.megaduck.MegaDuck`; [megaduck.md](megaduck.md)). All 25 No-Intro
images reach their titles, and two games agree with MAME 0.285 on every instruction, cycle and
write; that the Duck behaves as a DMG-CPU B is a hypothesis no unit has tested.

### Install and play

PyPy 3.11 is the intended interpreter; CPython works, more slowly.

    pip install -e '.[frontend]'          # pygame-ce, which ships PyPy wheels
    python -m gameboy_python play "Tetris (World) (Rev 1).zip"

A window with picture, sound, keyboard and gamepad (`frontend.py`): a Game Boy Color for a
cartridge that asks for one, else the DMG. Battery saves (and an MBC3's clock) are kept in
`NAME.sav` beside the image. Without a window:

    python -m gameboy_python rom.gb --frames 60          # run, print the serial text
    python -m gameboy_python rom.gb --protocol mooneye   # run to LD B,B, report pass/fail

Boot ROMs are bring-your-own and never committed. The board boots from the real one when it
finds it (`--boot`, `GAMEBOY_BOOT_ROM`, or a No-Intro `[BIOS]` directory in
`GAMEBOY_NOINTRO_DIR`; hashes in [start-here.md](start-here.md) "Boot ROMs"), and
otherwise starts from the state the boot ROM leaves.

### References and tests

Nothing third-party is committed. `scripts/fetch_references.py` rebuilds `reference/` and
`tests/test_roms/` from `scripts/pinned_files.json` (the c-sp test-ROM bundle, Gekkio's prebuilt
Mooneye suite, GBCTR, RGBDS, pinned by SHA-256) and `scripts/pinned_repos.json` (repositories at
full commit SHAs: Pan Docs, GBCTR, the test suites, SameBoy, docboy). msinger's dmg-sim, dmg-schematics and gbdoc
and GateBoy were used until 2026-11-26 and are set aside for furrtek's wishes, their lineage's root
author ([provenance.md](provenance.md) "Author respect"). Closed-box and unlicensed emulator source
(Gambatte's emulator, GateBoy, giibiiadvance, mooneye-gb) is not fetched (the owner's rule of
2026-11-24; provenance.md), nor Pan Docs' `Gameboy_Camera.md`, which ends in a listing from
giibiiadvance. It needs `git` and `curl`.

    python scripts/fetch_references.py            # everything missing
    python scripts/fetch_references.py --verify   # check what is present
    python -m pytest -q                           # the suites, against the committed pass lists

| Script | What |
| --- | --- |
| `scripts/smoke.py` | the quick gate between edits: classics that must stay exact and Gambatte ROMs that have flipped |
| `scripts/compat_sweep.py` | the licensed No-Intro dumps against a locally built SameBoy, picture for picture; `--tier titles`, `all` or `failures`; `--model cgb` for the Color games |
| `scripts/gambatte_dmg08.py` | Gambatte's hardware verdicts; `--cgb --machine cgb-c` for the Color list |
| `scripts/shootout.py` | the Emulator Shootout's list, scored the way the leaderboard scores it |
| `scripts/sameboy_run.py` | SameBoy driven headless through ctypes, reading the Mooneye, blargg and GBMicrotest result protocols |
| `scripts/mame_trace.py` | MAME 0.285 per-instruction trace and I/O log ([mame-oracle.md](mame-oracle.md)) |
| `scripts/count_mbcs.py` | cartridge-type coverage over a local No-Intro set |
| `scripts/nursery.py` | gives PyPy a 1 MB nursery before a runner fans out over the cores (about five times the sweep throughput) |
