# SPDX-License-Identifier: MIT
"""Run a Game Boy ROM: ``python -m gameboy_python ROM.gb``.

    python -m gameboy_python rom.gb --frames 60                  # run, print the serial text
    python -m gameboy_python rom.gb --boot real --frames 400     # boot from the real boot ROM
    python -m gameboy_python rom.gb --protocol mooneye           # run to LD B,B, report pass/fail
    python -m gameboy_python rom.gb --trace out.jsonl --steps 100000
    python -m gameboy_python play rom.gb                         # a window: gameboy_python.frontend

The ROM is a raw image or a zip holding one. ``--boot`` is ``skip`` (the default), ``real`` (your
No-Intro boot ROM, read in place), or a path to a raw or zipped image. ``--png FILE`` saves the
last completed frame (grey shades, 160x144); ``--wav FILE`` saves the sound.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

from gameboy_python import GameBoy, load_cartridge
from gameboy_python.boot import find_boot_rom, read_image
from gameboy_python.frontend import read_rom
from gameboy_python.image import write_png
from gameboy_python.testrom import run_blargg_ram, run_blargg_serial, run_mooneye
from gameboy_python.trace import write_trace

PROTOCOLS = {
    "mooneye": run_mooneye,
    "blargg-serial": run_blargg_serial,
    "blargg-ram": run_blargg_ram,
}


def write_wav(path: Path, pcm: bytes, rate: int) -> None:
    import wave

    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm)


def boot_image(choice: str) -> tuple[bytes | None, str]:
    if choice == "skip":
        return None, "skip-boot state"
    if choice == "real":
        return find_boot_rom("DMG")
    return read_image(Path(choice)), f"boot ROM {choice}"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["play"]:
        from gameboy_python.frontend import main as play

        return play(argv[1:])
    parser = argparse.ArgumentParser(
        prog="python -m gameboy_python", description=__doc__.split("\n\n")[0]
    )
    parser.add_argument("rom", type=Path)
    parser.add_argument("--boot", default="skip", help="skip, real, or a path")
    parser.add_argument("--frames", type=int, default=60, help="frames to run (default 60)")
    parser.add_argument(
        "--protocol", choices=sorted(PROTOCOLS), help="run until a test ROM's result"
    )
    parser.add_argument("--trace", type=Path, metavar="FILE", help="write a JSONL trace")
    parser.add_argument("--steps", type=int, default=100_000, help="boundaries to trace")
    parser.add_argument("--png", type=Path, help="save the last completed frame as a PNG")
    parser.add_argument("--wav", type=Path, help="save the sound as a 44.1 kHz 16-bit stereo WAV")
    args = parser.parse_args(argv)
    image, label = boot_image(args.boot)
    if image is None and args.boot not in ("skip", "real"):
        parser.error(f"no boot image for {args.boot!r}")
    try:
        rom = read_rom(args.rom)
    except (OSError, zipfile.BadZipFile, IndexError) as error:  # IndexError: an empty zip
        parser.error(f"no image in {args.rom}: {error}")
    gb = GameBoy(load_cartridge(rom), boot_rom=image)
    gb.apu.capture = args.wav is not None
    print(f"[{gb.cartridge.header.title!r}, {gb.cartridge.header.board}; {label}]", file=sys.stderr)
    if args.trace:
        with args.trace.open("w") as stream:
            write_trace(gb, args.steps, stream)
        print(f"[{args.steps} boundaries traced to {args.trace}]", file=sys.stderr)
        return 0
    if args.protocol:
        result = PROTOCOLS[args.protocol](gb)
        sys.stdout.write(
            result.text if result.text.endswith("\n") or not result.text else result.text + "\n"
        )
        print(
            f"[{result.protocol}: {'PASS' if result.passed else 'FAIL'}; regs {result.registers}; "
            f"{result.frames} frames, {result.t_cycles} T]",
            file=sys.stderr,
        )
        if args.png:
            write_png(args.png, gb.ppu.frame)
        return 0 if result.passed else 1
    samples = bytearray()
    for _ in range(args.frames):
        gb.run_frames(1)
        if args.wav:
            samples += gb.apu.take_samples().tobytes()
    if args.png:
        write_png(args.png, gb.ppu.frame)
    if args.wav:
        write_wav(args.wav, bytes(samples), gb.apu.sample_rate)
    text = gb.serial.output.decode("ascii", "replace")
    sys.stdout.write(text if text.endswith("\n") or not text else text + "\n")
    print(f"[{gb.ppu.frames} frames, {gb.t} T]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
