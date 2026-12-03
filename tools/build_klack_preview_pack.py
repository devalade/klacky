#!/usr/bin/env python3
"""Build a Clacky (Mechvibes v1) pack from Klack's published preview WAVs.

Klack serves per-key preview samples at
    https://cdn.tryklack.com/sounds/preview/<slug>/<scancode>-down.wav
    https://cdn.tryklack.com/sounds/preview/<slug>/<scancode>-up.wav
Only the demo-loop keys exist (13 for milky-yellow), so this assembles the
press samples into one sprite and spreads them across the keys Klack does not
publish, instead of letting one clip cover the whole board.

Usage: build_klack_preview_pack.py <samples-dir> <out-dir> <pack-id> "<Name>"
"""
import array
import glob
import json
import os
import sys
import wave

SR = 44100
GAP_MS = 8

# Scancodes Clacky's KeycodeMap can address (macOS virtual key -> these).
ALL_CODES = [
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
    "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25",
    "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37",
    "38", "39", "40", "41", "42", "43", "44", "45", "46", "47", "48", "49",
    "50", "51", "52", "53", "54", "55", "56", "57", "58", "59", "60", "61",
    "62", "63", "64", "65", "66", "67", "68", "69", "71", "72", "73", "74",
    "75", "76", "77", "78", "79", "80", "81", "82", "83", "87", "88", "3675",
    "3676", "57372", "57373", "57397", "57400", "57415", "57416", "57417",
    "57419", "57421", "57423", "57424", "57425", "57427",
]


def load_mono(path):
    with wave.open(path) as w:
        assert w.getnchannels() == 1 and w.getframerate() == SR, path
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
    return a


def to_stereo(a):
    out = array.array("h")
    for x in a:
        out.append(x)
        out.append(x)
    return out


def main(src_dir, out_dir, pack_id, pack_name):
    clips = {}
    for path in glob.glob(f"{src_dir}/*-down.wav"):
        clips[os.path.basename(path).split("-")[0]] = load_mono(path)
    if not clips:
        sys.exit("no -down.wav samples found")
    codes = sorted(clips)

    sprite = array.array("h")
    slices = {}
    for code in codes:
        start_ms = len(sprite) / 2 / SR * 1000
        stereo = to_stereo(clips[code])
        sprite.extend(stereo)
        sprite.extend([0] * (int(GAP_MS / 1000 * SR) * 2))
        # +2 samples of headroom so the final transient sample is never cut
        frames = len(stereo) // 2
        slices[code] = [round(start_ms, 6), round((frames + 2) / SR * 1000, 6)]

    defines = {}
    exact = 0
    i = 0
    for code in ALL_CODES:
        if code in slices:
            defines[code] = slices[code]
            exact += 1
        else:
            defines[code] = slices[codes[i % len(codes)]]
            i += 1

    os.makedirs(out_dir, exist_ok=True)
    with wave.open(f"{out_dir}/sound.wav", "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(sprite.tobytes())

    json.dump({
        "id": pack_id,
        "name": pack_name,
        "key_define_type": "single",
        "includes_numpad": True,
        "sound": "sound.wav",
        "defines": defines,
    }, open(f"{out_dir}/config.json", "w"), indent=2)

    print(f"samples: {len(codes)} ({', '.join(codes)})")
    print(f"exact keys: {exact}  rotated keys: {len(defines) - exact}  "
          f"sprite: {len(sprite) / 2 / SR:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
