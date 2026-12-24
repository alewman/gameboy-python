<!-- SPDX-License-Identifier: MIT -->
# Compatibility: the Game Boy and Game Boy Color library, boot to 60 seconds

**Board:** gameboy-rust-fast `6e77644`, the family's fast fork of gameboy-rust (not public, so a
reader cannot check that commit out). Its proofs reach back to this repository at `3d1d93e`, its
own reference, which is older than gameboy-rust's (`b298d24`); no later commit here changes what a
Game Boy or a Game Boy Color does. **Date:** run 2026-12-22, judged 2026-12-23. **Runs:** 3,578,
one for each licensed No-Intro dump on each machine row it is for: 2,150 on the Game Boy (`dmg-b`) and 1,428 on the Game Boy Color (`cgb`). A cartridge made
for both is run on both. **Each run:** the real boot ROM, 3,600 frames of 70,224 cycles from power-on,
nothing pressed, no save, every RAM byte 0; pictures at frames 600, 960, 1,500, 2,400 and 3,600.

**Changed since:** 32 of the 35 runs that failed were done again on 2026-12-23, on this repository's own
board, once their chips were added: 27 at `b8e8370` (HuC1, HuC3, Mani's menus) and 5 with the chips as at `6565960`
(3 MBC7, 1 MBC6, 1 TAMA5). The counts below include them; the section "Built since the
sweep" lists them.

Not in the set: Unl, Proto, Beta, Demo, Sample, Aftermarket, Pirate and Program dumps.

## What this shows, and what it does not

- It shows what a cartridge **boots to with nothing pressed**. No game was played, but for the few
  under "Built since the sweep". One counted as
  "came up" may still fail in play, or sound wrong: sound was not judged.
- Pictures at 600, 960 and 1,500 were compared with SameBoy (`c458e7c`, run as a closed box). It is a
  detector, not a judge: a difference does not say which of the two is right, and "same" is not
  "as the console does it". The pictures at 2,400 and 3,600 were compared with nothing.
- The Rust tier ran the sweep (it does not have the new chips yet). Eight games were run on this board
  too and gave the same five pictures.

## Summary

| At 60 s | Game Boy | Game Boy Color | All |
| --- | ---: | ---: | ---: |
| moving (the picture changed after frame 2,400) | 1,494 | 1,028 | 2,522 |
| still title, menu, language choice or notice | 639 | 399 | 1,038 |
| **came up** | **2,133** | **1,427** | **3,560** |
| not run: the camera, not built then | 3 | 0 | 3 |
| the game's own "Game Boy Color only" page | 12 | 0 | 12 |
| the boot ROM refuses the cartridge | 1 | 1 | 2 |
| garbled (a Color game on a Game Boy) | 1 | 0 | 1 |
| **not up** | **17** | **1** | **18** |
| **runs** | **2,150** | **1,428** | **3,578** |

No run ended in an error, a locked CPU or a blank screen from start to end. The 15 runs in the
"Color only", "refuses" and "garbled" lines show in SameBoy too, so but for the 3
cameras no run is left that only this board fails. On 2026-12-22 there were 35 (28 dumps): 3,528 came up. Coming up is not the same as a
chip done right: the chips added since rest on documents, and parts of them are stand-ins.

Against SameBoy, frames 600, 960 and 1,500, 3,575 runs:

| Result | Game Boy | Game Boy Color | All |
| --- | ---: | ---: | ---: |
| same: equal at all three | 1,595 | 975 | 2,570 |
| near: equal to a SameBoy picture within 30 frames | 493 | 410 | 903 |
| differs at first; same or near once both start with equal RAM | 38 | 17 | 55 |
| differs still | 20 | 25 | 45 |
| SameBoy's picture is blank at all three, this board's is not | 1 | 1 | 2 |

SameBoy fills its RAM at random at power-on; this board starts from zeros. Every run that differed in the sweep was
therefore repeated: SameBoy four more times, SameBoy with its RAM zeroed, and the board with its RAM
filled with $FF and with random bytes. For all 55 the board's own picture moves with the fill too.

"Near" is mostly the frame count, not the board. SameBoy ends a frame at each vertical blank, the board
every 70,224 cycles, so an LCD-off spell parts the two. With SameBoy's cycles counted, 737 of the
sweep's 889 have an equal picture within one frame's time at all three checkpoints. The 40 with a gap over 2.5 frames
at a checkpoint that was not white were run again with equal RAM: 34 came within one frame. Six stay open: Dragon Quest
Monsters - Terry no Wonderland on the Game Boy (3 dumps, 18 frames at 600), NBA in the Zone 2000 (2)
and Nakayoshi Cooking Series 1. In seven runs a second random start of SameBoy showed no equal picture.

## Built since the sweep (2026-12-23)

On 2026-12-22 the board failed 35 runs of 28 dumps. All 35 were run again on this board as the sweep
ran them (real boot ROM, 3,600 frames, nothing pressed), and looked at by eye:

| Chip | Runs | Dumps | Came up | Against SameBoy |
| --- | ---: | ---: | ---: | --- |
| HuC1 (type $FF) | 11 | 9 | 11 | 6 same, 5 near |
| HuC3 (type $FE) | 12 | 7 | 12 | 3 same, 9 near |
| MMM01 with Mani's menu (type $11) | 4 | 4 | 4 | 4 same |
| MBC7 (type $22) | 3 | 3 | 3 | 3 same |
| MBC6 (type $20) | 1 | 1 | 1 | SameBoy stays blank: no comparison |
| TAMA5 (type $FD) | 1 | 1 | 1 | SameBoy stays blank: no comparison |
| Camera (type $FC) | 3 | 3 | not run as the sweep runs; built last | |

The camera is in the board now ([cartridge.md](cartridge.md)); the counts above are from before it.
The three camera dumps were run by themselves with scripted keys: title, menu, viewfinder, and a
photograph taken and saved in each (OBSERVED, by eye, compared with nothing).

What the chips do, from which documents, and what is only a stand-in: [cartridge.md](cartridge.md).

Scripted key presses took these further (OBSERVED, judged by eye, compared with nothing):

- HuC1: *Pocket Bomberman* (Japan) and *Nectaris GB*, into a stage and a battle map. In *Pocket
  Bomberman*'s GB KISS menu, receiving a file waits for light that never comes; B ends it with the
  game's own "communication failed" page.
- HuC3: *Robopon - Sun Version*: its clock set to 13:40 and seen to go on, a new game, a save in the
  game, and after a restart from the save file "Continue", the same room and the clock at 13:43.
  *Pocket Family GB 2*: a new game up to choosing the first family.
- Mani 4 in 1: all 16 games of the four cartridges start from the menu and answer to the keys. With the board's
  MMM01 as it was before 2026-12-23 the menus showed, but the chosen game crashed (8 of 8 tried).
  The first game of *Momotarou Collection 2*, also an MMM01, starts too.
- MBC7: *Kirby Tilt 'n' Tumble*: laid flat and calibrated, into the first stage, where Kirby rolls right,
  left, up and down as the tilt is set; an option changed in the menu is still changed after a
  restart from the save file. *Command Master*: a name entered, into the story.
- MBC6: *Net de Get*: past the title into its room and the first talk. It can download nothing here.
- TAMA5: *Game de Hakken!! Tamagotchi - Osutchi to Mesutchi*: the clock's page, an egg chosen and named,
  the egg hatched, the game's clock going on; after a restart from the save file "Continue", the same
  pet and the clock a minute on.

When the HuC1, the HuC3 and Mani's menus were added, 43 other runs (41 on other chips) were compared
before and after, with keys pressed, picture by picture: the 41 are identical; the two MMM01
cartridges differ, by the correction. The MBC7, the MBC6 and the TAMA5 change no line that another
cartridge runs, so that comparison was not repeated.

## Since the last sweep

The last sweep was November 2026 (Game Boy at `401ac36`, Color at `9d1e640`), three pictures and one dump
a title. 2,810 of its answers have a new one beside them; 2,684 did not change.

**No regression was found**, and one small change is not settled (below). Every other game that looks worse than in November does so because the comparison changed (a white
checkpoint is judged on the next picture) or because SameBoy's RAM did, not because the board's pictures did.

| Change | Runs | Why |
| --- | ---: | --- |
| differs, now same | 31 | 7 Color games, all in the list of 2026-11-12 (double-speed STAT and others, validation.md); 24 Game Boy games, not traced one by one |
| differs, now near | 13 | 6 Color, 7 Game Boy; not traced one by one |
| same or near, now differs | 14 | the old sweep's board was run again: its three pictures are **identical** to the new ones in all 14. In 7 the checkpoint is white and is now judged on the next picture that is not (Tarzan, Love Hina Party, Other Life, Macross 7, Monopoly, Puchi Carat, Sanrio Carnival); in the other 7 SameBoy's random RAM decides (Tanimura Hitoshi, Chibi Maruko-chan, Puzzle Bobble 4, Doraemon no Study Boy 1 and 2, God Medicine, Ray-Thunder: "ram" or "phase" below) |
| same, now near | 60 | in 54 a checkpoint is white and is now judged on the next picture that is not; in 5 the pictures are equal within a frame's time or the old board gives the same three; Who Wants to Be a Millionaire - 2nd Edition (USA) was not settled (1.6 frames at 960). The old board was run again on 27 of the 60: identical in all 27 |
| near, now same | 7 | |
| error, now same | 1 | 3-pun Yosou: SameBoy's library had failed to load |

Pokemon Puzzle Challenge (USA, Australia), Pit-Fighter and Totsugeki! Papparatai (Game Boy) differed then, came out
equal or near in a later rerun, and differ again now: with equal RAM all three are the same as SameBoy.

## Causes, by number of runs

First the groups that do not come up, then the pictures that differ from SameBoy's. The rerun column is this
board at `fea49a4`.

| Group | Runs | Dumps | Signature (what the runs showed; OBSERVED where SameBoy is compared) | Examples | Rerun | Next experiment |
| --- | ---: | ---: | --- | --- | --- | --- |
| mapper-camera | 3 | 3 | type $FC | Game Boy Camera, Pocket Camera | built 2026-12-23, see above | a sweep run |
| bad-header | 2 | 2 | the header checksum is wrong (and in the test cartridge the logo too); the boot ROM never ends | Shantae (GBA Enhanced) (Switch), CGB Test Cartridge [b] | not rerun | none: SameBoy stops there too |
| phase | 21 | 21 | the same scene, with a random or animated part (rain, sparkles, snow, a pet's walk) at another point | Link's Awakening DX on the Game Boy (10 dumps), Nakayoshi Pet 3-5, Doraemon no Study Boy | not rerun | none planned: a picture cannot settle it |
| line | 12 | 12 | the first difference is one to eight whole or part lines: a change made while the picture is drawn lands on another line or dot | Dragon Warrior / Quest Monsters 2 (5), Hamster Paradise 2 (2), Tyrannosaurus Tex, Beyblade, Lodoss, Love Hina Party, Kaeru no Tame ni | 1 of 1 the same | Tyrannosaurus Tex: 7 dots of line 0 (152-158), the same in every picture from frame 372 on. Log the write on both sides and the dot it lands on |
| clock | 9 | 9 | equal pictures at other frame numbers, after a spell with the LCD off or at a white checkpoint | Samurai Shodown (3), Monopoly (2), Tarzan, Macross 7, Puchi Carat, Sanrio Carnival | not rerun | none planned: see below |
| steady | 3 | 3 | a part of the picture stands different, or a demo does, and no fill changes it | Baby Felix Halloween (letter colours), Pro Darts (32 dots in two tiles), LEGO Alpha Team | not rerun | Pro Darts: which writes to those two tiles does mode 3 refuse? |
| sameboy-blank | 2 | 2 | SameBoy (`c458e7c`) shows an empty screen at 600, 960 and 1,500 | Net de Get (MBC6), Game de Hakken!! Tamagotchi - Osutchi to Mesutchi (TAMA5) | | none: this detector has nothing to say about them |

**clock.** SameBoy's frame count falls behind its own clock when a game switches the LCD off, and the
board's checkpoints are fixed in time. In Samurai Shodown the two are 96.9 frames apart by frame 960
(OBSERVED, SameBoy's cycles counted). On the time axis its pictures are equal within 3.3 frames.
Of the nine, looked at every ninth frame from 300 to 1,650, Tarzan keeps 4 pictures of 151 without an equal one,
Sanrio Carnival 2 and Monopoly (USA) 1.

Notes that are HYPOTHESIS, all of them:

- *line* is one cause (when a write in the middle of a line takes effect, or when the interrupt that leads
  to it comes). The seven titles were not traced, and nothing here says that SameBoy is the right one.
- *phase* comes from random numbers seeded by time, a few cycles apart (seven of the 21 also move with the
  RAM fill). The earlier note in
  [validation.md](validation.md) that Dragon Warrior / Quest Monsters 2 is RAM-seeded randomness does not hold:
  it differs with equal RAM, and first in two whole lines of a fade.
- Pro Darts: a write to video RAM that one side refuses.

Mani 4 in 1 (Tetris, Alleyway, Yakuman, Tennis) shows its menu and counts as up, but it is run as an MBC3
from its header's $10. Pan Docs gives it a chip of its own, the M161, so choosing a game may fail. Not
tried. The other four Mani cartridges are MMM01s and start as such since 2026-12-23.

### To see one again

With `NO_INTRO_DIR` set and SameBoy built (validation.md), put dump names in a file, one a line, and run

    python scripts/compat_sweep.py --only FILE                 # the Game Boy row
    python scripts/compat_sweep.py --model cgb --only FILE     # the Color row

It prints `unsupported` for a missing chip and saves board | SameBoy | difference for the rest. The
dumps that differed are in `tests/compat_differs.txt` and `tests/compat_differs_cgb.txt`, each with its cause.
A "ram" game may come out as same: SameBoy's RAM is new each time.

## How the runs were sorted, and how well

This is the sweep of 2026-12-22 as it was run; the 32 runs of 2026-12-23 were all judged by eye.

| The rule said | Runs checked by eye | Agreed | Otherwise |
| --- | ---: | ---: | --- |
| still since before frame 2,400 (1,046) | all, as 895 distinct last pictures | 1,030 | 12 "Color only" pages, 2 refused by the boot ROM, 1 garbled, 1 Mani cart in a game |
| moving, random sample of 2,501 | 240 (frames 960, 1,500 and 3,600) | 240 | |
| differs from SameBoy after the repeats | 49 of 49, side by side | | 4 Mani carts, 3 of them moving |

- The rule alone would have passed all 19 runs that ran and did not come up (the two that the boot ROM refuses
  can also be told by the CPU's address). The Mani carts show why eyes are not enough: a wrong game looks like a game, and only
  the comparison found them.
- 0 failures in 240 random moving runs puts the unseen rate below about 1.2 % (95 %). The comparison covers
  the rest at its three frames only.
- One viewer (Claude) judged the pictures.

## The full table

[compatibility.tsv](compatibility.tsv) has one row a run: `dump`; `set` (GB or GBC, the No-Intro set); `row` (the
machine); `board` (the chip the header names); `class` and `cause` as above; `by` (`eye` or `rule`);
`sameboy`; `pixels` (the least number of differing pixels at the worst checkpoint, in the first
comparison); `last_change` (the last frame whose picture was new); `lit_600_3600` (pixels not of the
commonest colour at each of the five checkpoints, of 23,040).

## The runs that did not come up

### Camera (3 runs, 3 dumps; the chip was built on 2026-12-23, after these runs)

- Game Boy Camera (USA, Europe) (SGB Enhanced): Game Boy
- Game Boy Camera Gold (USA) (SGB Enhanced): Game Boy
- Pocket Camera (Japan) (Rev 1) (SGB Enhanced): Game Boy

### Refused by the boot ROM (2 runs, 2 dumps)

- CGB Test Cartridge (Japan) (En) [b]: Game Boy
- Shantae (World) (GBA Enhanced) (Switch): Color

### The game's own "Game Boy Color only" page (Game Boy row) (12 runs, 12 dumps)

- Klax (USA, Europe): Game Boy
- Logical (Europe): Game Boy
- Logical (USA): Game Boy
- Mask of Zorro, The (USA): Game Boy
- NHL Blades of Steel (USA): Game Boy
- Smurfs Nightmare, The (Europe) (En,Fr,De,Es): Game Boy
- Smurfs Nightmare, The (USA): Game Boy
- Spy vs Spy (USA): Game Boy
- Top Gear Pocket (Japan) (En) (Rumble Version): Game Boy
- Top Gear Pocket (USA) (Rumble Version): Game Boy
- Top Gear Rally (Europe) (Rumble Version): Game Boy
- V-Rally - Championship Edition (Europe) (En,Fr,De,Es): Game Boy

### Garbled (Game Boy row) (1 run, 1 dump)

- Tyrannosaurus Tex (World) (Piko Interactive): Game Boy
