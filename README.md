<!-- SPDX-License-Identifier: MIT -->
# gameboy-python

> **Lineage:** **gameboy-python** → gameboy-rust → gameboy-rust-fast → play-gb · cores:
> sm83-python, gb-apu-python · fixes start here and flow down by merges ·
> [family charter](https://github.com/alewman/emulator-lineage/blob/main/docs/charter.md)

Nintendo's Game Boy (1989) and Game Boy Color (1998) are handheld consoles built around one
chip that holds an 8-bit processor, a picture generator, four sound voices, a timer and a
serial port, with extra memory-switching hardware inside each game cartridge. This repository
is those consoles in plain Python, written as a reference: the picture is produced dot by dot,
every part advances on the processor's own bus cycles, and each behaviour names the source it
came from. The processor and the sound are separate repositories
([sm83-python](https://github.com/alewman/sm83-python),
[gb-apu-python](https://github.com/alewman/gb-apu-python)); everything else is here.

**Choose this repository** to study how a Game Boy works, to check a behaviour against named
tests, or to run a test program and see exactly what happens. It is slow: 60 pictures of a test
program took 17 seconds on CPython 3.14 (2026-12-22), where the console takes one; PyPy is
quicker and still below real time. To play, use the Rust version,
[gameboy-rust](https://github.com/alewman/gameboy-rust), which is this code transcribed.

## What works, and what does not

**Works.** The original Game Boy in four chip revisions (DMG-CPU 0, A, B, C; B is the
reference), the Pocket (MGB), the Super Game Boy's handheld half (SGB, SGB2) and the Game Boy
Color in two revisions (E, the reference, and C). Cartridge types ROM-only, MBC1 and its
multicarts, MBC2, MBC3 with its clock, MBC30, MBC5 (with rumble), and from documents alone MMM01,
HuC1, HuC3, MBC6, MBC7 (tilt), TAMA5 and the Game Boy Camera. The five commonest types of all are 98.9 % of
the licensed dumps counted in [docs/cartridge.md](docs/cartridge.md). Sound, battery saves, a window with keyboard and
gamepad. The Welback Mega Duck (1993), a Game Boy relative, as a provisional extra row.

**Not here.** The M161 cartridge, a lens for the Game Boy
Camera (it sees a fixed test picture unless a program supplies the light), a key or stick for the tilt (a
program can set it), the tones and alarms of the HuC3 and TAMA5, the Mobile Adapter, a second console on the link cable, the printer, an infrared port with anything
on the other side, and the Game Boy Advance's Game Boy mode. No boot ROM, game or other Nintendo
material is included.

**Not known.** No measurement here was taken from a console by this project; the judges are
other people's test programs and another emulator. Nothing models the chip below the level of
those tests: the gate-level models once consulted (msinger's dmg-sim, GateBoy) are set aside,
with everything built on furrtek's schematics, out of respect for that author's wishes, and no
other model of the whole chip is known. So where the original Game Boy's B and C revisions
might differ, nothing decides; the most detailed hardware test suite was captured on a C. How
long joypad inputs take to settle, and what STOP does on the original, are untested. Sound is
checked through registers, never against recorded audio. Games are compared with another
emulator (SameBoy), which finds differences but cannot say which side is right. The Mega Duck
behaving as a Game Boy inside is a HYPOTHESIS no unit has tested.

## A short example

Python 3.11 or newer; PyPy 3.11 is the intended interpreter, CPython works, more slowly. The
two cores are installed with it, from GitHub at fixed commits. This project is not on PyPI: the package
named `gameboy-python` there is another author's.

```console
git clone https://github.com/alewman/gameboy-python && cd gameboy-python
python -m pip install -e '.[dev]'         # add ,frontend for the window (pygame-ce)
```

```python
import sys
from pathlib import Path

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.image import write_png

rom = Path(sys.argv[1]).read_bytes()  # a game or test program you supply
gb = GameBoy(load_cartridge(rom))  # no boot ROM given: starts in the state it leaves
gb.run_frames(60)  # 60 pictures: about a second, less if the program turns the LCD off and on
assert gb.cpu.pc >= 0x0100  # the program is running
assert len(gb.ppu.frame) == 160 * 144  # the last finished picture, one shade a pixel
write_png(Path("frame.png"), gb.ppu.frame)
```

Save it as `example.py` and run `python example.py dmg-acid2.gb` (a free test program by Matt
Currie; any Game Boy image works). The same from the command line, and the window:

```console
python -m gameboy_python rom.gb --frames 60 --png frame.png   # run, print the serial text
python -m gameboy_python rom.gb --protocol mooneye            # run a test program to its verdict
python -m gameboy_python play "your game.zip"                 # needs the frontend extra
```

Boot ROMs are yours to supply and are never committed. The board boots from a real one when it
finds it (`--boot`, the `GAMEBOY_BOOT_ROM` variable, or a No-Intro `[BIOS]` folder under
`NO_INTRO_DIR` or `GAMEBOY_NOINTRO_DIR`); otherwise it starts from the state the boot ROM
leaves. Battery saves are kept in `NAME.sav` beside the game.

## How it is tested, and what each test proves

| Test | Its answers came from | Passing shows | It cannot show |
| --- | --- | --- | --- |
| Gambatte's test suite | results its author captured on two real consoles (a DMG-CPU C, a Color revision C) | 1,695 of 1,784 on the original, 2,893 of 3,221 on the Color: interrupt and picture timing as those two units did it | other revisions; the 417 that fail are open |
| Mooneye, blargg, AGE, GBMicrotest (481) | test programs whose verdicts their authors checked on named consoles | timers, interrupts, memory timing, the OAM corruption bug, cartridge chips, on the models each names | what no program probes |
| Mealybug Tearoom pictures | its author's own emulator, which he believes correct; photos of real screens accompany them | mid-line register changes pixel for pixel: 24 of 24 original, 20 of 21 and 24 of 27 Color | hardware truth directly: the expected pictures are emulator output |
| SameSuite, dmg-acid2, cgb-acid2, cgb-acid-hell | test programs by emulator authors, with stated hardware results or reference photos | Color sound outputs sample by sample; picture composition | timing (the acid tests) |
| GB Emulator Shootout list | the leaderboard's expected pictures | 257 of 258, scored as the leaderboard scores | more than the suites above: it is a selection of them |
| Licensed games against SameBoy, picture for picture | another emulator, run without changing it | most titles identical at three checkpoints; each difference is listed | which side is right |

Counts: the suites are held by `python -m pytest`, 1,548 tests collected with the test programs fetched; last run in full: see
[docs/status.md](docs/status.md). Gambatte's Color count is of 2026-12-23; its count on the original, and the Mealybug
and Shootout counts, were measured at `adb82c5` on 2026-12-02. The last game comparison is the
library sweep of 2026-12-22, run on the family's fast Rust fork of this board (not public): of
3,578 runs, one for each licensed dump on each machine it is for, 3,563 come up with nothing
pressed (35 of them run again on this board once their chips were built); against SameBoy 2,570 are the same, 906
near, and 45 still differ once both start with equal RAM
([docs/compatibility.md](docs/compatibility.md)). The last comparison run on this Python board
itself was in November 2026 ([docs/status.md](docs/status.md)).
Faults put in on purpose are recorded in docs/status.md for the Mega Duck row, the cartridge chips built
since 2026-12-23, the fixes after a code review and the fetch script; gameboy-rust runs them over the whole board.
[docs/status.md](docs/status.md) has every command, count, commit and date.

```console
python scripts/fetch_references.py   # test programs and documents at pinned revisions
python -m pytest -q                  # the suites against the committed pass lists (long)
python scripts/smoke.py              # the quick check between edits
```

`smoke.py` prints failures as they come and nothing else until its last line. On PyPy it took 24
minutes with `--jobs 1` on a busy machine (2026-12-23); CPython took about three times as long on five
of its programs. It starts 16 jobs unless told otherwise.

## Where it sits in the family

This is one of a family of emulators that keeps three versions of each part. The Python one
(this) is the specification, where hardware behaviour is defined and corrected;
[gameboy-rust](https://github.com/alewman/gameboy-rust) transcribes it line by line and must
match it on every bus cycle; a fast one (gameboy-rust-fast) makes that faster without changing
a cycle, and a web player (play-gb) runs the fast one. A bug found in a Rust version is
reported here, fixed here, and carried down by merges. It is built on separate cores, each with
its own versions: it depends on sm83-python at commit `40c387f` and gb-apu-python at `98d785a`.

## More to read

- [docs/README.md](docs/README.md): the index, the scripts, and what gathering the sources found.
- [docs/start-here.md](docs/start-here.md), [docs/timing.md](docs/timing.md),
  [docs/cartridge.md](docs/cartridge.md),
  [docs/undocumented-behavior.md](docs/undocumented-behavior.md): the hardware, with sources.
- [docs/status.md](docs/status.md) and [docs/validation.md](docs/validation.md): current counts;
  every judge, its pin, and the history of each result.
- [docs/provenance.md](docs/provenance.md): "Author respect" (what was set aside, and what backs
  each fact since); [docs/sgb.md](docs/sgb.md); [docs/megaduck.md](docs/megaduck.md).

## Licence and credits

MIT (see [LICENSE](LICENSE)) for what is in this repository; `pixels.py` keeps docboy's MIT
notice. The fetched material keeps its own terms, recorded per entry in the pin lists. Nothing
third-party is committed: no boot ROM, game, test program or document.

The picture is drawn by `pixels.py`, a translation of
[docboy](https://github.com/Docheinstein/docboy)'s pixel pipeline (MIT; notice in the module).
The facts come from Pan Docs, Gekkio's *Complete Technical Reference* and Mooneye suite, the
Gambatte test suite, blargg, AGE (c-sp), GBMicrotest (aappleby), Mealybug Tearoom and the acid
tests (Matt Currie), SameSuite and SameBoy (Lior Halphon), each cited where it is used.
msinger's dmg-sim, dmg-schematics and gbdoc and GateBoy were used until 2026-11-26 and are set
aside for furrtek's wishes, their lineage's root author
([docs/provenance.md](docs/provenance.md) "Author respect"). Closed-box and unlicensed emulator
source (Gambatte's emulator, GateBoy, giibiiadvance, mooneye-gb) is not fetched, nor the one page of
Pan Docs that ends in a listing from giibiiadvance.
