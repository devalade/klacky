# Klack preview audio (tryklack.com)

Klack's marketing site plays real samples from its packs. They are public on the CDN, unauthenticated, and identical to what the site plays, which makes them the only way to reproduce "the sound I hear on tryklack.com" without buying the app.

## URL scheme

```
https://cdn.tryklack.com/sounds/preview/<pack-slug>/<scancode>-down.wav
https://cdn.tryklack.com/sounds/preview/<pack-slug>/<scancode>-up.wav
```

Pack slugs seen in the bundle: `cardboard`, `cream`, `crystal-purple`, `japanese-black`, `milky-yellow`, `oreo`, `super-red`.

Verified properties (milky-yellow):

| | |
|---|---|
| format | mono, 44.1 kHz, 16-bit PCM WAV |
| duration | 71 to 96 ms down, ~98 ms up |
| level | RMS 0.041 on every sample, peak 0.46 to 0.79 |

Consistent RMS means do not normalise: it will undo the mastering. Concatenate as-is.

## Coverage

Only the keys used by the site's demo loop exist. For milky-yellow, 13 keys, everything else 404s:

| scancode | key | scancode | key |
|---|---|---|---|
| 17 | W | 37 | K |
| 18 | E | 38 | L |
| 19 | R | 46 | C |
| 23 | I | 47 | V |
| 25 | P | 57 | Space |
| 28 | Enter | 3675 | Left Command |
| 30 | A | | |

There is no `config.json`, no manifest, and no non-preview path (`/sounds/<slug>/...` is 404). The full per-key set lives inside the paid app.

## How the site plays them

From `assets/routes-*.js`: preloads 13 keys x (down, up), then schedules the down sample at the keystroke and the up sample 125 ms later, 250 ms per key. Pack metadata (brand, name, colors, slug) comes from `assets/switches/<slug>.json`; the audio never appears in those files.

## Finding the CDN path on another site

1. Pull the page HTML, list the scripts (`grep -o -E '/assets/[^\"]+\.js'` for Vite, `/_next/static/...` for Next).
2. Download them and grep for `sounds/`, `preview`, `decodeAudioData`, `.wav`, and a base-URL constant (`https://cdn.<domain>`).
3. The player usually looks like `fetch(`${BASE}/sounds/preview/${key}.wav`)` inside a `loadBuffer` method; that one line gives the whole scheme.
4. If the audio is decoded rather than fetched, there is nothing to download: patch and inspect instead.

```js
// run in the page, then trigger playback
const AC = window.AudioContext;
const od = AC.prototype.decodeAudioData;
AC.prototype.decodeAudioData = function (buf, ...r) {
  window.__bytes = new Uint8Array(buf.slice(0));   // <- exact file bytes
  return od.call(this, buf, ...r);
};
```

A network log can show nothing at all (no `<audio>`, no XHR entry) while the sound still plays, because the bytes go straight from `fetch` to `decodeAudioData`. Absence of audio in the resource list is not proof the site has no samples.

## Grab a full pack of previews

```bash
mkdir -p /tmp/klack-milky && cd /tmp/klack-milky
for c in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 \
         28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 \
         51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69 71 72 73 \
         74 75 76 77 78 79 80 81 82 83 87 88 3675 3676 57372 57373 57397 \
         57400 57415 57416 57417 57419 57421 57423 57424 57425 57427; do
  curl -s -o "$c-down.wav" -w "$c %{http_code}\n" \
    "https://cdn.tryklack.com/sounds/preview/milky-yellow/$c-down.wav"
  curl -s -f -o "$c-up.wav" "https://cdn.tryklack.com/sounds/preview/milky-yellow/$c-up.wav" || rm -f "$c-up.wav"
done
```

Then `python3 scripts/build_klack_preview_pack.py <dir> <out-dir> <pack-id> "<Name>"`.
