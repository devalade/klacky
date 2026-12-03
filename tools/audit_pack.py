#!/usr/bin/env python3
"""Audit a sprite-style Mechvibes pack (v1 or v2) before installing it.

Usage:
    python3 audit_pack.py <pack-dir>

Reports per-slice loudness, lead silence and how unique the clips are, so a
re-uploaded community pack with misaligned or duplicated slices gets rejected
before it lands in a player.
"""
import array
import json
import subprocess
import sys

SR = 44100


def decode(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1", "-ar", str(SR),
         "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = array.array("h")
    a.frombytes(raw)
    return a


def slices_from(cfg):
    if "definitions" in cfg:  # v2
        out = {}
        for name, body in cfg["definitions"].items():
            timings = body.get("timing") or []
            if timings:
                out[name] = (float(timings[0][0]), float(timings[0][1]))
        return out, cfg.get("audio_file") or cfg.get("sound")
    if cfg.get("key_define_type") == "single":  # v1 sprite
        out = {}
        for name, v in cfg.get("defines", {}).items():
            if isinstance(v, list) and len(v) >= 2:
                out[name] = (float(v[0]), float(v[0]) + float(v[1]))
        return out, cfg.get("sound")
    return {}, None


def main(pack_dir):
    cfg = json.load(open(f"{pack_dir}/config.json"))
    slices, audio = slices_from(cfg)
    if not slices or not audio:
        raise SystemExit("not a sprite pack (v2 definitions or v1 single expected)")

    a = decode(f"{pack_dir}/{audio}")
    seconds = len(a) / SR
    win = int(0.005 * SR)

    rows = []
    for name, (start, end) in slices.items():
        seg = a[int(start / 1000 * SR):min(int(end / 1000 * SR), len(a))]
        if not seg:
            rows.append((name, 0.0, 0.0, None))
            continue
        peak = max(abs(x) for x in seg) / 32768.0
        onset = None
        for i in range(0, max(1, len(seg) - win), win):
            chunk = seg[i:i + win]
            if (sum(x * x for x in chunk) / len(chunk)) ** 0.5 / 32768.0 > max(0.06 * peak, 0.003):
                onset = i / SR * 1000
                break
        rows.append((name, end - start, peak, onset))

    uniq = len({(round(s, 1), round(e, 1)) for s, e in slices.values()})
    silent = [r[0] for r in rows if r[2] < 0.02]
    late = [r[0] for r in rows if r[3] is None or r[3] > 20]
    peaks = [r[2] for r in rows]
    durs = [r[1] for r in rows]

    print(f"pack      {pack_dir}")
    print(f"audio     {audio}  {seconds:.2f}s")
    print(f"keys      {len(rows)}   unique clips {uniq}")
    print(f"clip ms   {min(durs):.0f} to {max(durs):.0f}")
    print(f"peak      {min(peaks):.2f} to {max(peaks):.2f}")
    print(f"silent    {len(silent)} {silent[:8]}")
    print(f"late >20ms {len(late)} {late[:8]}")

    problems = []
    if silent:
        problems.append("silent slices")
    if len(late) > 10:
        problems.append("slices padded with lead silence")
    if min(peaks) < 0.05:
        problems.append("recording ~25 dB too quiet")
    if uniq < 8:
        problems.append(f"only {uniq} clips shared across {len(rows)} keys")
    print("verdict   " + ("; ".join(problems) if problems else "clean enough to convert"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
