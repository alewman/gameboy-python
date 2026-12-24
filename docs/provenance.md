<!-- SPDX-License-Identifier: MIT -->
# Provenance

The licence findings for this repository are in [validation.md](validation.md): "Closed-box
sources removed (2026-11-24)" and the licence notes beside each source in its tables; the
family's verdict per source is emulator-lineage `docs/sources.md`. This file holds what is kept
apart from them.

## HuC1, HuC3 and Mani's MMM01 (2026-12-23)

- **Used, facts only:** Pan Docs `HuC1.md`, `HuC3.md`, `MMM01.md`, `M161.md` (CC0; the edit history
  names nobody from the lineage below); the two pages they cite, jrra.zone `/blog/huc1.html` and the
  gbdev forum's thread 744 (no licence stated: read for what the chips do, nothing copied). Two code
  listings in the thread were cut out before reading.
- **Run, not copied:** docboy's test suite (MIT, `e417e4e7`), its nine HuC3 programs, built in a
  scratch folder; SameBoy as a closed box, for pictures. No emulator's source was opened.

## MBC7, MBC6 and TAMA5 (2026-12-23)

- **Used, facts only:** Pan Docs `MBC7.md` and `MBC6.md` (CC0, at the
  pin); Microchip's data sheet DS21712C for the 93LC46/56/66 (the maker's copyright; from the Wayback
  Machine); the gbdev forum's threads 448 (MBC7), 544 (MBC6) and 469 (TAMA5) (no licence stated). Five
  code listings in the threads were cut out before reading.
- **Run, not copied:** docboy's 17 MBC7 programs (MIT, `e417e4e7`), built in a scratch folder; SameBoy as
  a closed box, for pictures. No emulator's source was opened.

## The Game Boy Camera (2026-12-23)

`cartridge/camera.py`, its tests and docs/cartridge.md "The Camera" were written from scratch from two
sources, for facts only: Mitsubishi's data sheet of the M64282FP (ver. 1.1E, 1998-05-21; not committed),
and the prose of Pan Docs' camera page, compiled by Antonio Niño Díaz. The writer
replaced an earlier version whose author had seen the page whole, and did not open that version, its
history or its reviews, the page itself, any of its copies, or any emulator's camera source, and made no
search for any. Nor were the Rust tiers opened.

**The prose file** (not committed; SHA-256 `6a74e654ef43aded0f1e85c280eeda04a19bfdaf38d9f0484908d5529c89f951`)
was made by the coordinator of this work on 2026-12-23, whose record of it this paragraph gives. Its source is
`src/Gameboy_Camera.md` of github.com/gbdev/pandocs, last changed by commit
`4ff0e07f740cdd089b7cb36ad10ddd28f9ba735d` (2026-09-14). That repository's licence file is CC0-1.0, but the
page also carries a GPL-2.0 listing, taken, as its text says, from the emulator GiiBiiAdvance. So a script
dropped every fenced, indented, `<pre>`, `<code>` and `<details>` block unseen, and sentences it had cut by
mistake were put back. Tables and figures inside those blocks went with them. What the writer received had
three names from the code in its sentences and no code. No link in the prose was followed.

The writer is a language model (Claude Opus 5.6). What it was trained on is not known in detail and may
include that page and such emulators, so "not opened" is a statement about this work, not about its
training. Each rule is therefore derived in cartridge.md from the two sources or from what the game was
seen to do; where neither gave an answer (how N changes a capture's time) the gap was left and named.
In that one place the writer thought it recalled a figure for the formula that had been removed. It did
not use it, and reported this; the gap is still open.

The game itself was run as a closed box, for the registers it writes and the RAM it reads.

## Author respect (2026-11-26)

This is respect, not law. furrtek objects to AI use of his work, and the family sets his work
and its lineage aside for that wish, whatever their licences allow (Aubrey, 2026-11-26;
emulator-lineage `docs/sources.md` at `d9b8ce2`: the "set aside (author's wishes)" verdict and
the Excluded row).

### What this repository used, when, and what replaced it

| Source | Lineage | Used here | Now |
| --- | --- | --- | --- |
| furrtek's DMG-CPU-Inside | the root | pinned until 2026-11-12, then moved to `reference/trash/`; never used in code | the leftover copy moved unopened to the backup folder |
| msinger's dmg-schematics (`28f66aed`) | "derived from the schematics in furrtek/DMG-CPU-Inside" (its README) | pinned from 2026-10-05; named as the place to settle the serial clock bit and joypad settling, which was never done | pin removed |
| msinger's gbdoc (`5ff3cb65`) | started from "Furrtek's schematics" | pinned from 2026-10-05; nothing cites it | pin removed |
| msinger's dmg-sim (`786f8c8a`) | simulates dmg-schematics | pinned and built (with Icarus Verilog from source) from 2026-10-05: the "die judge"; run on Mooneye `bits/mem_oam`; its `boot/quickboot.bin` was the second boot ROM choice in `boot.py`, `__main__.py --boot quick`, `scripts/sameboy_run.py` and the milestone 1 gate `tests/test_boot_variants.py::test_quickboot` | pins (dmg-sim and Icarus Verilog) removed; the quickboot path and its test removed; the boot order is now real ROM, then SameBoy's open ROM (labelled), else skip-boot |
| GateBoy / metroboy (`36797ad4`) | a gate-level port of furrtek's schematics | README read (clock phases, CPU "a guess", audio); source read before 2026-11-14 (C6, HYPOTHESIS); built as `reference/build-gateboy/GateBoyTests`, never driven; source unfetched since 2026-11-24 | the built binary moved to the backup folder |

The fetched trees and builds (`reference/src/dmg-sim`, `dmg-schematics`, `gbdoc`,
`reference/build-gateboy`, `reference/trash/excluded-2026-11-12/DMG-CPU-Inside`) moved
unopened to `/data/backup/gameboy-python-furrtek-lineage-2026-11-26/`. `reference/build-iverilog`
(Icarus Verilog, GPL-2.0, built only for dmg-sim) is not in the lineage; with nothing left to
simulate it moved to `/data/backup/gameboy-python-cleanup-2026-12-02/` on 2026-12-02, beside 520
stale `reference/build/compat_rom_*.tmp` copies `scripts/compat_sweep.py` had left. The repository's history before 2026-11-19 was reset to one commit, so earlier uses
are known from the documents only.

The earlier text "furrtek's DMG-CPU-Inside is not used" (validation.md, 2026-10-05 and
2026-11-19) was true of his repository and not of its derivatives, which were used as above.

### The facts

| # | Where | What | Set-aside source | Other evidence today | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | `board.py` `_skip_boot` (counter `$ABC8`) | the system counter's phase at the DMG boot hand-off | dmg-sim's quickboot ("what quickboot leaves") | TEST ROM: the only phase that passes Mooneye `boot_div-dmgABCmgb` (verified DMG ABC); OBSERVED 2026-11-26: this board running the real DMG boot ROM reaches `$ABC8` at `$0100` | backed |
| 2 | `board.py` `_skip_boot` (`ppu.place(153, 396, 1)`) | the PPU's line, dot and mode at the hand-off | dmg-sim's quickboot | OBSERVED 2026-11-26: the board on the real DMG boot ROM reaches line 153, the same dot, mode 1; TEST ROM: Mooneye acceptance (66) passes with the phase moved 4 dots early or 4 late and fails `ppu/stat_irq_blocking` 8 dots late (ablation). FITTED within that window | backed (bounded) |
| 3 | `serial.py` (`SERIAL_PHASE_T`) | the serial divider's phase | dmg-schematics named as unread ("UNVERIFIED there") | TEST ROM, FITTED: Mooneye `serial/boot_sclk_align` with `boot_div` | backed (the lineage was only named) |
| 4 | start-here.md "Joypad and serial"; undocumented-behavior.md open item 1 | which counter bit clocks the serial port | "take it from the die (dmg-schematics)", never done | the board's bit 7 is SameBoy's reading (`GB_serial_master_edge`), FITTED to Mooneye `boot_sclk_align` | backed as FITTED; a console probe timing SB shifts against DIV would make it MEASURED |
| 5 | undocumented-behavior.md table row 14 | how joypad rows combine and how long inputs take to settle | "read dmg-schematics", never done | DOC: Pan Docs `Joypad_Input.md`; TEST ROM: Gambatte `jpadirq_*` (dmg08) | **needs new evidence** for the settling time: a console probe reading P1 on successive cycles after a select write |
| 6 | timing.md "Where in the M-cycle" | a read is sampled late in the M-cycle, a write driven in its second half | GateBoy's README (phases A-H) | DOC: GBCTR `appendix/external-bus.typ`; TEST ROM: Mooneye `*_timing`, blargg `mem_timing`, GBMicrotest families | backed |
| 7 | timing.md "OAM corruption"; undocumented-behavior.md C8; validation.md | some OAM-bug cases are not deterministic on real hardware | dmg-sim's README | OBSERVED by SameBoy's author on his DMG (`Core/memory.c` line 70) | backed |
| 8 | start-here.md, `machines.py` | DMG-CPU B is the reference revision | "the only revision with a die-level model" (dmg-sim, GateBoy, dmg-schematics) | Mooneye's fleet includes a DMG-CPU B; Mealybug has `expected/DMG-CPU B` pictures | backed (the decision stands; one of its reasons is gone) |
| 9 | undocumented-behavior.md C1; validation.md "not available"; handoff-brief milestones 2 and 6 | a DMG-CPU B vs C (blob) difference is decided on dmg-sim | dmg-sim | none | **needs new evidence**: any suspected B/C split is an open item until a DMG-CPU B console runs the ROM |
| 10 | start-here.md "The APU"; undocumented-behavior.md row 11, C6 | dmg-sim named as an APU judge ("11 of 12 `dmg_sound`"; "dmg-sim is") | dmg-sim | TEST ROM: blargg `dmg_sound` 12/12; SameBoy as detector. No APU constant was decided by dmg-sim (validation.md milestone 4: the wave constants were fitted to blargg) | backed (the naming was wrong) |
| 11 | sm83-python, inherited through the pinned core | the halted bus and the HALT wake | dmg-sim | see sm83-python `docs/provenance.md` "Author respect": DIE (Gekkio's VHDL) and TEST ROM (Mooneye `halt_ime1_timing2-GS`, `di_timing-GS` fail with one extra wake cycle, ablation on this board 2026-11-26) | backed |

Counts: 11 facts; 9 backed by other evidence (1-4, 6-8, 10, 11), 2 needing new evidence (5, 9).
No behaviour changed: the quickboot boot ROM was a choice of program, not of hardware
behaviour, and the skip-boot state it had stood for is the real boot ROM's on this board.

Statements about the set-aside sources themselves (C6's GateBoy audio, C7's quickboot result,
dmg-sim's speed and fitted delays, "every miss run on dmg-sim") are kept, dated, as history.

**Gates.** No rung was the die rung here: dmg-sim was a judge to consult, never a gate. The
one gate that used the lineage, milestone 1's `test_quickboot` (the 66 Mooneye ROMs booted from
quickboot), is removed; `test_real_boot_rom` (the same ROMs from Nintendo's ROM, read in place)
and the skip-boot suites carry the claim. The Rust tiers' rung 4 listed `mooneye-dmg-quick/*`
jobs (they read quickboot through this repository's `reference/`); the carry-down is done:
gameboy-rust `cd31eff` ("drop the quick boot"), merged into gameboy-rust-fast as `5a64cc9`, every
rung passing against this repository at `3d1d93e` (`980ad91` in both; gameboy-rust-fast
`df766a0`).

### Lineage notes on the judges that remain

- **GBMicrotest** (aappleby, MIT): "All tests in this repo have been checked on real hardware
  (version DMG-CPU-08 I believe)" (its README), so its verdicts are hardware results. It was
  written "to debug GateBoy", by GateBoy's author. Its tests are his own, checked on real
  hardware, so they are not in furrtek's lineage: **kept** as a gate (481 passes; Aubrey,
  2026-11-26; emulator-lineage `docs/sources.md`, the test-suites row).
- **Pan Docs** (CC0): lists Furrtek among its authors and links his schematics and his Game Boy
  Printer page in its references. Checked page by page on 2026-12-02: the next section.
- **SameBoy** (Expat), **Mooneye** (MIT), **GBCTR** and **gb-research** (Gekkio, own decap of
  an SGB-CPU 01), **Mealybug Tearoom**, **SameSuite**, **AGE**, **blargg**, **Gambatte's
  suite**, **docboy**, **dmg/cgb-acid2**: their fetched trees name none of furrtek, his
  schematics, msinger's works or GateBoy (searched 2026-11-26).
- **Not candidates**: emu-russia/dmgcpu (CC0) builds on msinger's dmg-schematics ("the main
  source of both correct schematics and signal names", its README), and msinger's visual-sm83
  is his own schematics' model: both in the lineage.
- **SonoSooS's *Gameboy CPU internals*** credits emu-russia/dmgcpu, so it is in the lineage
  too: **set aside by Aubrey, 2026-11-26** (sm83-python's open question answered). This
  repository never pinned it; its one citation, the `_stop` docstring in `board.py`, now names
  Pan Docs' STOP page with LIJI's flowchart and SameBoy `stop()`, which were beside it. The STOP
  outcomes on DMG stay untested here (HYPOTHESIS; sm83-python provenance.md S11-S12 say what
  would settle them). No behaviour changed.

### Pan Docs, page by page (2026-12-02)

Every Pan Docs page this repository cites for a fact (in `src/` and in docs/start-here.md,
timing.md, undocumented-behavior.md, cartridge.md, sgb.md, validation.md: 40 pages), at the
pinned `0191af06`, was checked two ways. **The page text**: searched for furrtek, DMG-CPU-Inside,
msinger, dmg-sim, dmg-schematics, gbdoc, GateBoy, metroboy, dmgcpu, emu-russia, SonoSooS,
aappleby and "schematic". **The page's history**: gbdev/pandocs issues and pull requests (bodies,
comments and reviews, through GitHub's search) for furrtek, DMG-CPU-Inside, schematic(s),
msinger, dmgcpu, GateBoy and SonoSooS, each hit read; the timer diagrams' commits through the
GitHub API. No page text attributes anything to furrtek or his lineage; four pages' histories
do, and one editor (SonoSooS, whose *Gameboy CPU internals* is set aside) touched two of them.

| Pan Docs page(s) | What the board takes (where) | Lineage found | Other evidence | Result |
| --- | --- | --- | --- | --- |
| `Timer_and_Divider_Registers.md`, `Timer_Obscure_Behaviour.md` | the counter, TIMA's falling-edge rule, the one-M-cycle reload and its write rules, the DIV-write and TAC-change edges, the TAC-disable glitch (`timer.py`, `machines.py` `tac_disable_glitch`); DIV-APU on the counter's bit 12 falling edge, a DIV write ticking it (`board.py`) | not in the text. History: pull request #543 (2024, the timer-bug rewrite and its diagrams): "The bulk of this research hails from @Gekkio's currently-unpublished (...) schematics (DMG-CPU-Inside was originally being used, but several finer yet crucial details were unclear; gekkio cleared those up)"; issue #492 (2023) on the DIV-APU tap: "that section was written referencing DMG-CPU-Inside" | TEST ROM: Mooneye `acceptance/timer/*` (13, hardware-checked) and `rapid_toggle` (which overrules Pan Docs' "CGB no" for the TAC glitch); SameSuite `apu/div_write_trigger*`, `div_trigger_volume_10` (pass, `tests/cgb_suites_pass.txt`); blargg `dmg_sound` 12/12 | **backed**: every rule the board takes has a hardware-run test; the diagrams are partly in the lineage and nothing here rests on them alone |
| `Power_Up_Sequence.md`, `Hardware_Reg_List.md` | the post-boot registers and I/O (`board.py` `_skip_boot`, `_skip_boot_cgb`), the register map | not in the text. History: pull request #535 (2024, SonoSooS: registers not set by the boot ROM marked `??`, "likely from schematics" as the future proof); his Pan Docs edit, not his set-aside document | TEST ROM: Mooneye `boot_regs-*`, `boot_hwio-*` (pass); the board running the real boot ROMs | **backed** |
| `Audio.md`, `Audio_details.md`, `Audio_Registers.md` | the DIV-APU rates, the mixer and the high-pass named in start-here.md and timing.md; the channel rules are gb-apu-python's | not in the text (`Audio_details.md` credits a figure to LIJI32). History: pull request #633 (2025, merged; NR43 clock shifts 14 and 15 freeze the noise channel, "EVER and ETOV are not connected (...) DMG-CPU-Inside 20_CHANNEL4.png"); issue #471 (2023; NR31 is 8 bits, "according to both dmg-cpu-inside and SameBoy") | inherited through the pinned core: gb-apu-python's `_noise_period` freezes on shifts 14 and 15, which SameBoy's 14-bit noise counter also implies (OBSERVED, `Core/apu.c` at `c458e7c5`: `counter &= 0x3FFF`, read through `1 << shift`; whether SameBoy took it from the same schematic is not known); NR31's 8 bits are SameBoy's and blargg `dmg_sound` 02's (TEST ROM) | **inherited**: NR31 backed; the NR43 freeze has only SameBoy beside the schematic and is reported to gb-apu-python for its own provenance (a CGB reading PCM34 with NR43 shift 14 would settle it) |
| `Serial_Data_Transfer_(Link_Cable).md` | the 8,192 Hz and 262,144 Hz clocks, MSB first, $FF received with nothing attached (`serial.py`) | not in the text. History: issues #558 and #564 (2024, open) reason from DMG-CPU-Inside about open transfers and writing SB after SC; neither is in the pinned text and the board takes neither | TEST ROM: Mooneye `serial/boot_sclk_align` (facts 3 and 4 above); every blargg ROM reports through an internal-clock transfer | **backed** |
| `Rendering.md`, `pixel_fifo.md`, `STAT.md`, `LCDC.md`, `Interrupt_Sources.md`, `OAM.md`, `Accessing_VRAM_and_OAM.md`, `Palettes.md`, `Window.md`, `Scrolling.md`, `Tile_Data.md`, `Tile_Maps.md` | the frame (456 dots, 154 lines), mode 3's length and the object penalty, the discarded first fetch, the STAT write glitch and blocking, line 153, object priority, VRAM/OAM/palette locking (`ppu.py`, `pixels.py`, `machines.py`) | none. History: pull request #379 (the "Rendering Internals" overhaul, which names schematics) is open and unmerged, so not in the pinned text | TEST ROM: Mooneye `ppu/*`, Gambatte, Mealybug, dmg-acid2, GBMicrotest; the pixel pipeline is docboy's (MIT) | **clean** |
| `OAM_Corruption_Bug.md`, `OAM_DMA_Transfer.md`, `Memory_Map.md` | the OAM bug's triggers and patterns (`ppu.py`, `oam_bug`), the DMA's bus conflicts (`dma.py`), $FEA0-$FEFF reads (`fea0_read`) | none | TEST ROM: blargg `oam_bug` (8), Mooneye `oam_dma/*`, Gambatte `fexx_*` dumps | **clean** |
| `Joypad_Input.md` | the P1 rows and the joypad interrupt (`joypad.py`); fact 5's settling | none | TEST ROM: Gambatte `jpadirq_*`; fact 5's settling time still needs a probe (unchanged) | **clean** (fact 5 stays open) |
| `CGB_Registers.md` | KEY0, KEY1, HDMA, OPRI, $FF72-$FF75 (`board.py`) | none (pull request #580, KEY0, matched a search word; its body, comments and reviews name no lineage source) | TEST ROM: SameSuite `dma/*`, Gambatte CGB lists, Mooneye CGB | **clean** |
| `Reducing_Power_Consumption.md` ("Using the STOP Instruction") | the STOP outcomes (`board.py` `_stop`) | none ("Source: Lior Halphon" on the flowchart). `CPU_Instruction_Set.md` beside it links SonoSooS's set-aside gist; it is not cited here | SameBoy `stop()` (OBSERVED); STOP on a DMG stays untested (HYPOTHESIS, as already noted) | **clean** |
| `MBC1.md`, `MBC2.md`, `MBC3.md`, `MBC5.md`, `MMM01.md`, `The_Cartridge_Header.md`, `External_Connectors.md` | the MBCs and the header table (`cartridge/`) | none | TEST ROM: Mooneye `emulator-only/mbc*`, rtc3test, MBC3-Tester; MMM01 is documents only (as noted in cartridge.md) | **clean** |
| `SGB_*.md` (7 pages) | the SGB packets, commands, VRAM transfer and border (`sgb.py`, `joypad.py`) | none | snes-python running the real SGB BIOS (`sgb.py`); `tests/test_sgb.py` | **clean** |
| `References.md`, `Authors.md`, `Gameboy_Printer.md` | nothing (no printer here) | Furrtek among the authors; links to his schematics and his printer write-up | n/a | **not used** |

Result: no fact this board takes from Pan Docs rests only on furrtek's lineage. No evidence tag
here is lowered, nothing goes to the probe queue from this repository, and no behaviour changed.
The one thin point is in the pinned sound core (the NR43 freeze), for gb-apu-python to record. The
`0191af06` pin is older than Pan Docs' 2026-11 register edits (#702, #708); a repin re-runs the
history search.

### Replacing a die-level answer

No respect-clean model of the DMG SoC is known. What could answer the questions dmg-sim
answered: a DMG-CPU B console with a flash cartridge running the probe ROMs (rows 5 and 9, and
sm83-python's 24 HALT cases); or a Super Game Boy (SGB-CPU 01, the die Gekkio traced) with a
Game Boy flash cartridge in Aubrey's Super Famicom (the Super Game Boy and the cartridge would
be new hardware; the family's rule today is emulation only). Either is a decision for Aubrey, and any
behaviour change that came of it would be a separate one.

## The Mega Duck row (2026-12-02)

What `megaduck.py` and `cartridge/megaduck.py` were written from (docs/megaduck.md has each fact
with its tag):

| Source | Terms | How used |
| --- | --- | --- |
| megaduck-info (bbbbbr, git `555c6fe`) | CC0-1.0 | facts, cited by section: register addresses, the LCDC bit table, the sound data conversions (MDI's two C expressions restated as Python), the mappers, start-up |
| bbbbbr's Mega Duck `hardware.inc` | gbdev base CC0-1.0; the fork states no licence | facts only, as checked by megaduck-python (not opened again here) |
| Sean Riddle, "Mega Duck Cart Dumping" | none stated | facts: the traced latch (D0, /RESET), the MD2 bank-0 line (tier 5, from MESS) |
| megaduck-python `4a1cb7c` (census, docs) | MIT (the family's) | the 25 SHA-1s and their mappers; the unknowns U1-U10, C1-C3 |
| MAME 0.285, `megaduck` driver | binary run as a closed box | outputs only: per-instruction PC/SP/cycles, write logs and end-of-run snapshots (`scripts/megaduck_mame_compare.py`) |

Not read: MAME's Game Boy and Mega Duck source files (`nintendo/gb.cpp`, `bus/gameboy/*`,
`video/gb_lcd.cpp`, `sound/gb.cpp`). Aubrey's 2026-11-26 ruling lets MAME's BSD-3 files be read
for facts, but MAME's Game Boy files may carry furrtek's lineage, so here they are treated as
set aside until their provenance is checked (an open question for Aubrey). Gameboy_MiSTer
(`rtl/megaswizzle.sv`, unlicensed, possibly in the same lineage), SameDuck and the Analogue Pocket
core were not opened. ManCloud's laptop schematics (GPL-3.0 documents) were not used: the
laptops are not built.

**Author respect:** megaduck-info's README credits Sean Riddle, Ruud van Falier, Nitro2k, Toxa,
Youkal3, Zwenergy, Inside Gadgets, Kuddel and ManCloud and cites MAME and MiSTer; none of the
furrtek lineage (megaduck-python's check, 2026-11-26). No fact in the row comes from a source in
the lineage. No Pan Docs fact was added for the row.

## Note, 2026-12-22 (documentation pass, at `f8289fc`)

Nothing above was changed; this records what has moved since.

- "Pan Docs, page by page" says the NR43 freeze "is reported to gb-apu-python for its own
  provenance". Until 2026-12-22 gb-apu-python's `docs/provenance.md` held no record of it; on
  that day a note "Author respect" was added there (branch `docs-2026-12-22`), restating the
  finding with its status, needs new evidence. The line in gb-apu-python's `_noise_period`
  still carries no evidence tag (a source change, reported, not made).
- The carry-down named under "Gates" is complete in gameboy-rust; the Rust tier's reference is
  now this repository at `b298d24` (gameboy-rust `5ad80b3`, 2026-12-09).
- The README was rewritten on 2026-12-22. Its sentence on dmg-sim, dmg-schematics, gbdoc and
  GateBoy is carried over in "Licence and credits", and "What works, and what does not" says
  what is undecided since they were set aside (facts 5 and 9 above). No document of this pass
  cites a set-aside source as evidence.
- The backup-folder paths above, and in validation.md's "Die-level models", name a folder on
  the machine the work was done on, outside this repository. They were left as written: this
  pass does not edit the text of an author-respect record.
