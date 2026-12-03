# Mechvibes pack formats and Clacky internals

Sources: `github.com/hainguyents13/mechvibes` (docs/soundpack-config-v2.md) and `github.com/jasonzh0/Clacky` (`Clacky/Core/{SoundPack,SoundPackLoader,KeycodeMap,AudioEngine}.swift`).

## v2 (what mechvibes.com serves today)

```json
{
  "id": "mk-yellow",
  "name": "Gateron Milky Yellow",
  "author": "someone",
  "config_version": "2",
  "definition_method": "single",
  "audio_file": "concatenated_audio.wav",
  "definitions": {
    "KeyA": { "timing": [[31542, 31712]] },
    "Space": { "timing": [[51541, 51828]] }
  },
  "options": { "recommended_volume": 0.8, "random_pitch": false }
}
```

- Timings are absolute `[start_ms, end_ms]` in the shared audio file.
- A key may list several timings (variants); pick one or emit several files.
- `definition_method` is `single` (one shared audio file) or `multi` (per-key files).

## v1 (what Clacky 0.2.0 decodes)

```json
{
  "id": "mk-yellow",
  "name": "Gateron Milky Yellow",
  "key_define_type": "single",
  "includes_numpad": false,
  "sound": "sound.wav",
  "defines": { "30": [101.8, 97.8], "57": [616.8, 97.8] }
}
```

- Sprite mode (`single`): `defines` values are `[start_ms, duration_ms]`, not end time.
- Multi mode (`key_define_type: "multi"`): values are file names relative to the pack dir; `sound` may be absent.
- Any other `key_define_type` returns nil from the loader, so the pack silently disappears from the menu.

## Clacky 0.2.0 loader and engine facts

- Discovery: bundle `Resources/SoundPacks/` first, then `~/Library/Application Support/Clacky/SoundPacks/`; duplicate ids keep the bundle copy. Sorted by display name.
- Canonical audio graph: 44.1 kHz, stereo, Float32, 16 voice pool. 48 kHz and mono sources are converted on load, ogg is decoded natively via CoreAudio.
- Fallback key when a scancode has no slice: `any`, then `30` (A), then the first loaded buffer.
- `decode()` failure logs `Clacky: failed to decode pack sound file at <path>` via NSLog, which lands in unified log.
- Prefs live in `com.clacky.Clacky`: `clacky.selectedPackID`, `clacky.volume`, `clacky.playOnKeyUp`, `clacky.launchAtLogin`.

## Clacky / Mechvibes scancodes

Clacky translates macOS virtual key codes to iohook/uIOhook scancodes, so config keys are the numeric iohook codes. W3C `code` name to code:

| name | code | name | code | name | code |
|---|---|---|---|---|---|
| Escape | 1 | KeyA..KeyL | 30..38 | F1..F10 | 59..68 |
| Digit1..Digit0 | 2..11 | Semicolon | 39 | NumLock | 69 |
| Minus | 12 | Quote | 40 | Numpad7..9 | 71..73 |
| Equal | 13 | Backquote | 41 | NumpadSubtract | 74 |
| Backspace | 14 | ShiftLeft | 42 | Numpad4..6 | 75..77 |
| Tab | 15 | Backslash | 43 | NumpadAdd | 78 |
| KeyQ..KeyP | 16..25 | KeyZ..KeyM | 44..50 | Numpad1..3 | 79..81 |
| BracketLeft | 26 | Comma | 51 | Numpad0 | 82 |
| BracketRight | 27 | Period | 52 | NumpadDecimal | 83 |
| Enter | 28 | Slash | 53 | F11, F12 | 87, 88 |
| ControlLeft | 29 | ShiftRight | 54 | NumpadEnter | 57372 |
| NumpadMultiply | 55 | ControlRight | 57373 | NumpadDivide | 57397 |
| AltLeft | 56 | AltRight | 57400 | Home | 57415 |
| Space | 57 | ArrowUp | 57416 | PageUp | 57417 |
| CapsLock | 58 | ArrowLeft | 57419 | ArrowRight | 57421 |
| End | 57423 | ArrowDown | 57424 | PageDown | 57425 |
| Delete | 57427 | MetaLeft | 3675 | MetaRight | 3676 |

No mapping exists for PrintScreen, ScrollLock, Pause, Insert; drop those keys.

## mechvibes.com API (used for sourcing)

```bash
curl -s "https://mechvibes.com/api/sound-packs?q=milky&limit=50"
```

Returns `{packs:[...]}` with `slug`, `shortId`, `switchName`, `keyboard`, `zipSize`, `downloads`, `revision`, `soundSource`. Filter on `switchName` and prefer larger `zipSize` (more per-key samples) plus alignment, not download count.

The only accepted query param is `q`; `query=`, `search=`, `switchName=` are ignored and return the default list.

Download from a pack page (`https://mechvibes.com/sound-packs/<slug>`) by pulling the `/api/sound-packs/mv-<hex>/download` href out of the HTML.

## Klack (tryklack.com)

Paid Mac app, packs (CherryMX, Japanese Black, Everglide Crystal Purple, Oreo, Flurples Cardboard, Gateron Milky Yellow, Keychron Super Red, NovelKeys Cream) are in-app assets. Marketing page has zero audio URLs. Purchase is a Stripe link or the App Store. Nothing extractable for Clacky; substitute a Mechvibes recording of the same switch.
