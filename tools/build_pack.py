#!/usr/bin/env python3
"""Build a Clacky (Mechvibes v1) sound pack from a Mechvibes v2 pack directory.

Usage:
    python3 build_pack.py <src-pack-dir> <out-dir> <pack-id> "<Display Name>"

- decodes the concatenated audio with ffmpeg
- trims each key clip to its press transient (drops leading room tone and the
  later release event)
- normalises each clip to a common peak so quiet recordings stay usable
- re-concatenates the cleaned clips into one sprite WAV and writes a v1
  config.json that points at the new offsets
"""
import array
import json
import math
import os
import subprocess
import sys
import wave

SR = 44100
CH = 2
GAP_MS = 12
TARGET_PEAK = 0.85

NAME2CODE = {
    "Escape": "1", "Digit1": "2", "Digit2": "3", "Digit3": "4", "Digit4": "5",
    "Digit5": "6", "Digit6": "7", "Digit7": "8", "Digit8": "9", "Digit9": "10",
    "Digit0": "11", "Minus": "12", "Equal": "13", "Backspace": "14", "Tab": "15",
    "KeyQ": "16", "KeyW": "17", "KeyE": "18", "KeyR": "19", "KeyT": "20",
    "KeyY": "21", "KeyU": "22", "KeyI": "23", "KeyO": "24", "KeyP": "25",
    "BracketLeft": "26", "BracketRight": "27", "Enter": "28", "ControlLeft": "29",
    "KeyA": "30", "KeyS": "31", "KeyD": "32", "KeyF": "33", "KeyG": "34",
    "KeyH": "35", "KeyJ": "36", "KeyK": "37", "KeyL": "38", "Semicolon": "39",
    "Quote": "40", "Backquote": "41", "ShiftLeft": "42", "Backslash": "43",
    "KeyZ": "44", "KeyX": "45", "KeyC": "46", "KeyV": "47", "KeyB": "48",
    "KeyN": "49", "KeyM": "50", "Comma": "51", "Period": "52", "Slash": "53",
    "ShiftRight": "54", "NumpadMultiply": "55", "AltLeft": "56", "Space": "57",
    "CapsLock": "58", "F1": "59", "F2": "60", "F3": "61", "F4": "62", "F5": "63",
    "F6": "64", "F7": "65", "F8": "66", "F9": "67", "F10": "68", "NumLock": "69",
    "Numpad7": "71", "Numpad8": "72", "Numpad9": "73", "NumpadSubtract": "74",
    "Numpad4": "75", "Numpad5": "76", "Numpad6": "77", "NumpadAdd": "78",
    "Numpad1": "79", "Numpad2": "80", "Numpad3": "81", "Numpad0": "82",
    "NumpadDecimal": "83", "F11": "87", "F12": "88", "NumpadEnter": "57372",
    "ControlRight": "57373", "NumpadDivide": "57397", "AltRight": "57400",
    "Home": "57415", "ArrowUp": "57416", "PageUp": "57417", "ArrowLeft": "57419",
    "ArrowRight": "57421", "End": "57423", "ArrowDown": "57424",
    "PageDown": "57425", "Delete": "57427", "MetaLeft": "3675",
    "MetaRight": "3676",
}


def decode(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "quiet", "-i", path, "-ac", str(CH), "-ar", str(SR),
         "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = array.array("h")
    a.frombytes(raw)
    return a


def frame_rms(a, start, end):
    """RMS of interleaved stereo frames [start, end) in frames."""
    n = end - start
    if n <= 0:
        return 0.0
    total = 0
    for i in range(start * CH, end * CH):
        v = a[i] / 32768.0
        total += v * v
    return math.sqrt(total / ((end - start) * CH))


def clean_clip(a, start_ms, end_ms):
    """Trim one raw slice to a tight press hit, normalised to TARGET_PEAK."""
    start = int(start_ms / 1000 * SR)
    end = int(end_ms / 1000 * SR)
    seg = a[start * CH:end * CH]
    frames = len(seg) // CH
    if frames < 40:
        return None

    win = int(0.004 * SR)  # 4 ms analysis window
    env = [frame_rms(seg, i, min(i + win, frames))
           for i in range(0, frames, win)]
    peak = max(env) if env else 0.0
    if peak < 0.02:  # essentially silent slice
        return None

    # Walk back from the loudest window until the attack begins, so slices that
    # were cut with room tone in front of them start exactly on the transient.
    peak_idx = env.index(peak)
    onset_idx = peak_idx
    while onset_idx > 0 and env[onset_idx - 1] > max(0.06 * peak, 0.003):
        onset_idx -= 1
    onset = max(0, onset_idx * win - int(0.001 * SR))

    # Cut at the start of a second (release) event, or when the tail dies out.
    cut = None
    for i in range(onset_idx + 1, len(env)):
        if env[i] > 0.22 * peak and (i - onset_idx) * win > 0.025 * SR:
            cut = i * win - int(0.010 * SR)
            break
    if cut is None:
        for i in range(len(env) - 1, onset_idx, -1):
            if env[i] > 0.02 * peak:
                cut = i * win + int(0.015 * SR)
                break
    if cut is None:
        cut = frames

    cut = max(cut, onset + int(0.035 * SR))
    cut = min(cut, onset + int(0.17 * SR), frames)

    clip = seg[onset * CH:cut * CH]
    clippeak = max((abs(x) for x in clip), default=0) / 32768.0
    if clippeak <= 0.0001:
        return None
    gain = TARGET_PEAK / clippeak

    # 6 ms fade-out so the trimmed tail never clicks
    n = len(clip) // CH
    fade = min(int(0.006 * SR), n)
    out = array.array("h")
    for i in range(n):
        g = gain
        if fade and i >= n - fade:
            g *= (n - i) / fade
        for c in range(CH):
            v = int(clip[i * CH + c] * g)
            out.append(max(-32768, min(32767, v)))
    return out


def build(src_dir, out_dir, pack_id, pack_name):
    cfg = json.load(open(f"{src_dir}/config.json"))
    audio = cfg.get("audio_file") or cfg.get("sound")
    if not audio:
        raise SystemExit("config has no audio_file/sound; multi-file packs are not handled")
    a = decode(f"{src_dir}/{audio}")

    # one cleaned clip per unique raw timing, shared by every key using it
    cache = {}
    sprite = array.array("h")

    def place(key):
        t = cfg["definitions"][key]["timing"][0]
        raw = (round(float(t[0]), 1), round(float(t[1]), 1))
        if raw not in cache:
            clip = clean_clip(a, float(t[0]), float(t[1]))
            if clip is None:
                cache[raw] = None
            else:
                start_ms = len(sprite) / CH / SR * 1000
                sprite.extend(clip)
                sprite.extend([0] * (int(GAP_MS / 1000 * SR) * CH))
                cache[raw] = (start_ms, len(clip) / CH / SR * 1000)
        return cache[raw]

    defines = {}
    dropped = []
    for key in cfg["definitions"]:
        code = NAME2CODE.get(key)
        if not code:
            continue
        placed = place(key)
        if placed is None:
            dropped.append(key)
            continue
        defines[code] = [round(placed[0], 3), round(placed[1], 3)]

    os.makedirs(out_dir, exist_ok=True)
    with wave.open(f"{out_dir}/sound.wav", "wb") as w:
        w.setnchannels(CH)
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

    print(f"keys mapped: {len(defines)}  dropped: {len(dropped)}  "
          f"unique clips: {sum(1 for v in cache.values() if v)}  "
          f"sprite: {len(sprite)/CH/SR:.2f}s")
    if dropped:
        print("dropped:", sorted(dropped))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    build(*sys.argv[1:5])
