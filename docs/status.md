<!-- SPDX-License-Identifier: MIT -->
# Status

Every gate (rung) of this board: the command, its count, and the commit and date it was measured
(methodology, "Documents"). The history behind each number is in [validation.md](validation.md);
what the board is and how to run it is in the [README](../README.md).

## Everything together (2026-12-24, code at `0842d10`)

The new camera (`2673351`) with the other cartridge chips' documents and a code review's fixes, which were
written beside an earlier camera and brought here without it. The sections below were each
measured before this. The dumps were run before the camera's follow-up `2673351`, which changes
comments, documents and tests only.

| Check | Command | Count |
| --- | --- | --- |
| The files that touch the change, at `2e86ed9`: camera, board, frontend, cartridges, HuC, MBC6, MBC7, TAMA5, fetch script, import, layout and DMG 0 tests | `python -m pytest -q`, those files, PyPy 3.11 | 390 passed |
| The camera, board, frontend, import and layout tests, at `2e86ed9` | the same, CPython 3.14 | 184 passed, 1 skipped (pygame is not installed there) |
| Tests in the repository | `python -m pytest --collect-only -q` | 1,548 with the test programs fetched, 1,239 without |
| The three camera dumps as the sweep runs them (real boot ROM, 3,600 frames, nothing pressed) | scratch script on `compat_sweep.py`'s functions | 3 came up, each showing its title and near SameBoy's pictures (equal within 28 frames at 600, 960 and 1,500) |
| Every test | `python -m pytest -q`, PyPy 3.11 | 1,548 passed, none failed or skipped, at `0e4dbd1` on 2026-12-24 (1 h 53 min, one process on a busy machine; cores sm83-python `40c387f` and gb-apu-python `98d785a`). Since then `src` has changed only in comments, docstrings and the text of one install message |

**Where to go on:** nothing is left open in this section; what the camera still lacks is in the next one.

## The Game Boy Camera (2026-12-23, on `6565960`)

Built: the camera's cartridge (`cartridge/camera.py`), written from the sensor's data sheet and the prose
of Pan Docs alone ([provenance.md](provenance.md)), and `set_phi` on the connector, which the board calls when
the speed switches. **Nothing in it was checked on a cartridge**, and no test program checked on one is
known. [cartridge.md](cartridge.md) "The Camera" has 14 HYPOTHESIS rules, one FITTED number, and one thing known to be
missing: how the N bit changes a capture's time.

| Check | Command | Count |
| --- | --- | --- |
| Unit tests | `python -m pytest -q tests/test_camera.py` | 141 passed on CPython 3.14 and on PyPy 3.11 |
| Seeded faults in the new rules | scratch script | 89 of 90 caught by `tests/test_camera.py`; the last (a reading held at 256, not 255) changes nothing, as no limit is over 255. Three were missed at first and got a test each |
| The same after the follow-up of 2026-12-24 (tags, documents, three rules tested) | as above | 149 passed on both; 4 more faults, 4 caught |
| Every test (before the follow-up) | `python -m pytest -q`, PyPy 3.11, run in parts by file | 1,476 of 1,476 passed (1,335 before, and the 141 of `tests/test_camera.py`) |
| The three dumps, with keys | scratch script | menu, viewfinder, a photograph taken and saved in each; cartridge.md |

**Owed by the Rust tiers:** the chip, `set_phi`, and the camera in their state files. **Owed here:** a way for the
frontend to supply light.

## The page that is not fetched (2026-12-23, `2d2ba10`)

`scripts/fetch_references.py` leaves out Pan Docs' `Gameboy_Camera.md`, which
ends in a listing from a GPL emulator, and calls it an error in a tree fetched earlier:
`tests/test_fetch_references.py`, 2 passed on CPython 3.14 and PyPy 3.11, 4 of 4 seeded faults caught;
Pan Docs fetched for real once, the page absent from the tree and from the clone's store.

## A code review's findings (2026-12-23, at `8214efe`)

Changed: a `run_frames` frame with the LCD off is a frame of time; a VRAM DMA ends when its
destination passes $FFFF (`e2e9b84`); an MBC3's clock trailer may be 44 bytes, is never put into the
RAM, and gives each register only its bits; images of any size reach all their banks; the seconds of a
halted MBC3 clock; a save file that does not fit is renamed, not written over (`bdee5f9`); the session is
saved when that file was moved away during play (`4974d63`). What each
rests on: [validation.md](validation.md), the section of the same name.

These counts were measured on the same code with an earlier camera beside it, which is no longer here.

| Check | Command | Count |
| --- | --- | --- |
| The Donkey Kong picture | in `tests/test_sgb.py` | was pinned at 600 `run_frames` frames, and is now at the 600th picture, with the same digest ([timing.md](timing.md), "A frame") |
| Gambatte's hardware verdicts, CGB-04c on `cgb-c` | `python scripts/gambatte_dmg08.py --cgb --machine cgb-c --skip-boot` | 2,893 of 3,221 (was 2,892; `dma_dst_wrap_2` gained), each directory's count that of `tests/gambatte_cgb04c_pass.txt` |
| Seeded faults in the new rules | scratch script | 50 of 50 caught by the unit tests (6 of them in the last fix); 1 more changes nothing that can be seen and is not counted |
| Sizes of the 3,064 licensed dumps of the Game Boy and Color sets | scratch script | all powers of two, so none is filled up; 9 unlicensed, pirate, prototype, demo and beta dumps are |

**Owed by the Rust tiers:** all of the above that they have a counterpart for: the DMA's end, the bank
masks, the clock trailers, the halted seconds, the frame with the LCD off and the kept save.

## MBC7, MBC6 and TAMA5 (2026-12-23, at `6565960`)

Built, a commit each: the MBC7 with its tilt sensor and EEPROM (`545283d`), the MBC6 with its flash
(`cdbc512`) and the TAMA5 with its processor's commands and its clock (`6565960`). The rules, their evidence and the stand-ins are
in [cartridge.md](cartridge.md). No test program checked on one of these chips is known, so all three
rest on documents; the TAMA5 rests on forum posts alone. The tilt is two numbers on the cartridge
that a frontend may set; none does yet.

| Check | Command | Count |
| --- | --- | --- |
| Unit tests | `python -m pytest -q tests/test_mbc7.py tests/test_mbc6.py tests/test_tama5.py` | 82 passed on CPython 3.14 and on PyPy 3.11 (26, 23, 33) |
| Seeded faults in the new rules | scratch script | 152 of 152 caught by the chip's own test file (MBC7 50, MBC6 47, TAMA5 55); 1 more, in the MBC6, changes nothing that can be seen and is not counted |
| Which chip each image gets, before and after, 4,918 images of the six Game Boy sets | scratch script | 5 change, all refused before: 3 MBC7, 1 MBC6, 1 TAMA5 |
| Their 5 runs that failed the sweep | scratch script on `compat_sweep.py`'s functions | 5 came up; compatibility.md |
| docboy's 17 MBC7 programs, a detector | scratch script | 17 of 17 |

One cartridge object moved to a second board loses its clock's time since the last command: a limit,
stated in cartridge.md, with a test each for the HuC3 and the TAMA5.

**Owed by the Rust tiers:** the three chips, the two tilt numbers as an input, the EEPROM's
programming time on the board's cycles, the save layouts (the MBC6's and
the TAMA5's trailers, the MBC7's byte order), `tick_to` before a save, and the three chips in their
state files. This comes on top of the list below.

## HuC1, HuC3 and Mani's menus (2026-12-23, at `228975f`)

Built: the HuC1 and the HuC3 (`cartridge/huc.py`), Mani's 4 in 1 menus as MMM01s, the MMM01's masks
corrected, and `python -m gameboy_python GAME.zip` reads the image in the zip. The rules, their
evidence and the stand-ins are in [cartridge.md](cartridge.md). No test program checked on a HuC1 or
a HuC3 is known, so these rest on documents.

| Check | Command | Count |
| --- | --- | --- |
| Unit tests | `python -m pytest -q tests/test_huc.py` | 43 passed on CPython 3.14 and on PyPy 3.11 |
| Seeded faults in the new rules | scratch script | 71 of 71 caught by `tests/test_huc.py` |
| Every test | `python -m pytest -q`, PyPy 3.11, run in parts by file | 1,254 of 1,254 passed (1,211 before, and the 43 of `tests/test_huc.py`) |
| Smoke | `python scripts/smoke.py` | pytest 212/212, Gambatte DMG 141/144, CGB 242/253; 0 regressions, 0 gains |
| Which chip each image gets, before and after, 4,918 images of the six Game Boy sets | scratch script (at `b8e8370`; `228975f` does not touch the choice) | 22 change: 4 Mani (MBC1 to MMM01), 9 now HuC1, 9 now HuC3; 44 still refused |
| The 35 runs that failed the sweep | scratch script on `compat_sweep.py`'s functions | 27 came up, 8 refused (chips not built); compatibility.md |
| 41 runs of 40 other cartridges (ROM only, MBC1, MBC1M, MBC2, MBC3, MBC5) and 2 MMM01s, with keys, 900 frames | scratch script | the 41 identical in every picture, the RAM and the time; the 2 MMM01s differ by the correction |

**Owed by the Rust tiers:** both chips, Mani's rule, the header checksum asked of a HuC1 or HuC3,
the MMM01 correction, `tick_to` before a save, the HuC3's 140 bytes after the RAM, and the new chips
in their state files (a new format number there). Their reference is still `b298d24`.

## Checked 2026-12-22 (documentation pass, at `f8289fc`)

- **Collected, not run**: `python -m pytest --collect-only -q` finds 1,211 tests at `f8289fc`
  (CPython 3.14.4, test programs fetched), the count of the full run of 2026-12-09 at `b298d24`
  below. The full run was not repeated (it is long, and the machine is shared).
  `git diff b298d24 f8289fc -- src tests scripts` is one line of `scripts/fetch_references.py`.
- **Run today**, in a clean virtual environment with the cores installed from GitHub at their
  pins, without a boot ROM: the README's example (dmg-acid2, 60 frames, 17 s on CPython 3.14),
  `python -m gameboy_python ROM --frames 60 --png`, blargg `cpu_instrs` 01 with `--protocol
  blargg-serial` ("Passed") and Mooneye `instr/daa` with `--protocol mooneye` (PASS).
- **The Rust tier's reference** is `b298d24` since 2026-12-09 (gameboy-rust `5ad80b3`). The
  bullet that stood here, "Next pin for the Rust tiers: `adb82c5`, once tagged
  `gameboy-rust-pin-5`", is overtaken: no such tag was made, and gameboy-rust names the
  commit instead. The Mega Duck row (`b7bca77`) is still not in gameboy-rust.
- **Since `e02157e`**: `f8289fc` (the fetch script makes fetched files readable) and this
  documentation pass.
- **The library sweep of 2026-12-22** is in [compatibility.md](compatibility.md) (run on the Rust
  tier, 3,578 runs): 3,528 came up, 31 need a chip that is not built, 4 Mani multicarts start the
  wrong program, 15 stop as they do in SameBoy. The two `tests/compat_differs*.txt` lists are its.
  Since the sections above: 3,563 came up, and no dump in it needs a chip that is not built.
- **The game sweep before it** is November 2026 (validation.md): original Game Boy titles at `401ac36`, 1,281 same, 349 near, 67 different,
  18 unsupported, 1 error, 722 skipped; Color titles at `9d1e640`, 791 same, 282 near, 45
  different, 12 unsupported, 1,308 skipped; 32 of the 45 still different at `efdde44`
  (2026-11-12). Those commits are from before the history reset of 2026-11-19 and cannot be
  checked out from the public history.
- **Branches**: `main`; `author-respect` (merged, kept); `docs-2026-12-22` (this pass).
- There is no continuous integration in this repository.

## Where things stand (2026-12-02)

- **Cores pinned** (`pyproject.toml`): sm83-python `40c387f`, gb-apu-python `98d785a`, the
  cores' pushed mains. From the earlier pins (`1f312fa`, `d4393c6`): sm83-python changed
  comments and citations only; gb-apu-python added the AGB row and an odd-T hold in `run()`.
  The DMG and CGB rows replay unchanged on this board (below), and every count held.
- **Author respect**: furrtek's lineage is set aside (2026-11-26); 11 facts listed, 9 backed by
  other evidence, 2 needing new evidence (provenance.md "Author respect"). The Pan Docs page-by-page
  check is done (2026-12-02): no fact rests only on the lineage.
- **Mega Duck row** (`megaduck`, `b7bca77`, provisional): below, "The Mega Duck row". Not yet
  carried to the Rust tiers.
- (The "next pin for the Rust tiers" bullet of 2026-12-02 is overtaken: see "Checked
  2026-12-22" above.)

## The gates

Measured on 2026-12-02 on the tree of the repin commit, `adb82c5` (its documents aside, the same tree as `ff3c643` with the new pins), with PyPy
3.11 (7.3.20), `PYPY_GC_NURSERY=1M`, `nice taskset -c 0-19,21-31`, the real boot ROMs found
through `NO_INTRO_DIR`, and the cores installed at their pins.

| Rung | Command | Count | Measured |
| --- | --- | --- | --- |
| The suites against the pass lists (Mooneye, blargg, acid2s, SameSuite, AGE, GBMicrotest 481, Mealybug DMG 24/24, CGB D 20/20 held of 21, CGB C 24/24 held of 27, every 40th Gambatte ROM, SGB, cartridges) | `python -m pytest -q` | 1,110 passed, 1 skipped (the frontend test, without pygame) | `adb82c5`, 2026-12-02 |
| The suites after the SGB skip-boot hand-off (`_skip_boot_sgb`, the `sgb2` row's `boot_disable_value` $FF, `tests/test_mooneye_sgb.py`: Mooneye's S tests on both rows from skip-boot and from the real boot ROMs; docs/sgb.md) | `python -m pytest -q` | **1,211 passed** (pygame now installed: the frontend test runs), 0 failed; the new file 12 passed and 4 expected failures (`boot_div-S`, `boot_div2-S` from skip-boot on both rows) | `b298d24`, 2026-12-09 |
| Smoke, between edits | `python scripts/smoke.py` (`tests/smoke.txt`) | pytest 169/169, Gambatte DMG 141/144, CGB 242/253 (as listed); 0 regressions, 0 gains | `adb82c5`, 2026-12-02 |
| Gambatte's hardware verdicts, DMG-08 | `python scripts/gambatte_dmg08.py --skip-boot` (the pass list's start) | 1,695 of 1,784, the set of `tests/gambatte_dmg08_pass.txt` exactly; from the real boot ROM (no `--skip-boot`) the same 1,695 | `adb82c5`, 2026-12-02 |
| Gambatte's hardware verdicts, CGB-04c on `cgb-c` | `python scripts/gambatte_dmg08.py --cgb --machine cgb-c --skip-boot` | 2,892 of 3,221 (2,893 since 2026-12-23, above), the set `tests/gambatte_cgb04c_pass.txt` then held, exactly; from the real boot ROM 2,895: the same set and three `m2int_m3stat/nobg` ROMs (`m2int_nobg_m3stat_1`, `_2`, `m2int_nobg_scx7_m3stat_1`) that pass only from the boot's phase, under the old pins too | `adb82c5`, 2026-12-02 |
| GB Emulator Shootout | `python scripts/shootout.py` | 257 of 258 (left: daid `speed_switch_timing_ly`, GBC; SGB tests skipped) | `adb82c5`, 2026-12-02 |
| The sound core's streams, old pin against new | scratch script, see below | 31 of 31 ROMs identical | `adb82c5`, 2026-12-02 |
| Licensed No-Intro dumps against SameBoy | `python scripts/compat_sweep.py` | not run on this tier; the sweep of 2026-12-22 ran on the fast Rust fork: 3,555 of 3,578 runs came up ([compatibility.md](compatibility.md)); differences in `tests/compat_differs*.txt` | on this tier, last: validation.md |

Mealybug's three counts are held by `tests/test_pictures.py` and `tests/test_cgb_suites.py`
(the CGB D picture left out and the three CGB C ones are named there). GBMicrotest's 481 are
`tests/gbmicrotest_pass.txt`.

### The repin's proof that the DMG and CGB rows replay unchanged

gb-apu-python `d4393c6..98d785a` touches the DMG and CGB paths in three places: the wave
channel's volume (`(digit * quarters) >> 2` for the old shift: the same values for 0, 4, 2 and
1 quarters), the read masks (the same table unless the AGB row is chosen), and `run()`'s odd-T
hold (this board calls `tick()` only). Run, not only read: the board under both pins hashed every
M-cycle's `digital()`, the 44.1 kHz samples and `capture_state()` once a frame, for 300 frames
of blargg `dmg_sound` (12, DMG), `cgb_sound` (12, CGB, and 12-wave on `cgb-c`), five SameSuite
APU ROMs and dmg-acid2: 31 of 31 identical, with 30 distinct sample hashes among them. The sm83-python diff is
comments and docstrings only.

## The Mega Duck row (`megaduck`, 2026-12-02)

Added at `b7bca77` ([megaduck.md](megaduck.md)); the DMG path is unchanged (a subclass; `GameBoy`
only refuses a row it does not decode). Measured at `b7bca77` on 2026-12-02, PyPy 3.11,
`PYPY_GC_NURSERY=1M`, `nice taskset -c 0-19,21-31`, carts through `NO_INTRO_DIR`, MAME's logs
from megaduck-python's (git-ignored) `tests/mame_traces/`.

| Rung | Command | Count | Measured |
| --- | --- | --- | --- |
| Smoke (the DMG and CGB gate, after the row) | `python scripts/smoke.py --jobs 4` | pytest 169/169, Gambatte DMG 141/144, CGB 242/253; 0 regressions, 0 gains (the same as at `adb82c5`) | `b7bca77`, 2026-12-02 |
| The row: decode, conversions, holes, power-on, mappers, frontend pick, PyPy layout, the 25 No-Intro images to their titles | `python -m pytest -q tests/test_megaduck.py` | 84 passed (59 unit, the 25 images; run as 4 shards of 21) | `b7bca77`, 2026-12-02 |
| MAME lockstep, Armour Force (MD2, MAME's 3 s run of 2026-11-26) | `python scripts/megaduck_mame_compare.py ../megaduck-python/tests/mame_traces/megaduck-Armour_Force__World_/error.log "$NO_INTRO_DIR/Welback - Mega Duck/Armour Force (World).zip"` | agree: 1,119,253 instructions (PC, SP, T-cycles), 1,456 writes; last frame 22,724 of 23,040 pixels as MAME's snapshot | `b7bca77`, 2026-12-02 |
| MAME lockstep, Puppet Knight (MD1, a 12 s run with the `$B000` tap, 2026-12-02) | the same script on `megaduck-Puppet_Knight__World_` | agree: 4,440,869 instructions, 4,960 writes (1,379 to `$B000`, 306 sound); last frame identical | `b7bca77`, 2026-12-02 |
| Seeded faults (LCDC bits 6/0, LY/LYC, MD2 0 -> 0, NR32 unconverted) | by hand, the fast tests | 4 of 4 caught by `tests/test_megaduck.py`; the Armour Force lockstep catches none of the first two | 2026-12-02 |

Not run for this change: the full `pytest`, the Gambatte pass lists in full, the Shootout (the
coordinator's rule: curated smoke only; the change adds modules and one constructor check).

## Open

- Facts 5 (joypad settling) and 9 (any DMG-CPU B / C split) need a console probe (provenance.md;
  Aubrey's call: the family's rule today is emulation only).
- Three CGB-04c `m2int_m3stat/nobg` ROMs pass from the real CGB boot ROM and fail from
  skip-boot: the skip-boot hand-off's phase on `cgb-c` is not the boot ROM's for them. Not in
  the pass list (a gain seen only from the real boot is open, not kept).
- The two daid CGB tests pull against Gambatte's CGB-04c verdicts (validation.md, 2026-11-11);
  one is left in the Shootout.
- `scripts/compat_sweep.py` writes a ROM copy per worker to `reference/build/` and never removes
  it (520 had piled up by 2026-12-02).
