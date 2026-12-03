# macOS keyboard sound packs

15 mechanical keyboard sound packs in **Mechvibes v1** format, ready to drop into
[Clacky](https://github.com/jasonzh0/Clacky) (open source 0.2.x) or Mechvibes on macOS,
plus the tooling used to audit, trim, and convert them.

Typing on a laptop keyboard that sounds like a Gateron Milky Yellow is the whole point.

Repo name is `klacky`: Clacky is the player, Klack is where the reference recordings come from.

## Install

```bash
git clone https://github.com/devalade/klacky.git
cd klacky

# copy every pack
cp -R packs/* "$HOME/Library/Application Support/Clacky/SoundPacks/"

# or just one
cp -R packs/milky-yellow "$HOME/Library/Application Support/Clacky/SoundPacks/"
```

Then select it in Clacky, or set it from the shell (quit the app first, it rewrites
its defaults on exit):

```bash
osascript -e 'tell application "Clacky" to quit'; sleep 2
defaults write com.clacky.Clacky clacky.selectedPackID -string "milky-yellow"
defaults write com.clacky.Clacky clacky.volume -float 0.55
open -a Clacky
```

Mechvibes reads the same format from its own packs folder.

## Packs

| id | name | keys | layout | size |
|---|---|---|---|---|
| `milky-yellow` | Gateron Milky Yellow | 99 | single sprite, wav | 200K |
| `nk-cream` | NK Cream (Creamy) | 118 | per-key wavs, **sprite missing** | 1.4M |
| `nk-cream-dry` | NK Cream (Creamy, Dry) | 118 | per-key wavs, **sprite missing** | 548K |
| `holy-pandas` | holy pandas | 114 | press + release, mp3 | 64K |
| `cherrymx-red-abs` | CherryMX Red - ABS keycaps | 114 | single sprite, ogg | 2.2M |
| `cherrymx-blue-abs` | CherryMX Blue - ABS keycaps | 114 | single sprite, ogg | 2.0M |
| `cherrymx-brown-abs` | CherryMX Brown - ABS keycaps | 114 | single sprite, ogg | 1.8M |
| `cherrymx-black-abs` | CherryMX Black - ABS keycaps | 162 | single sprite, ogg | 2.5M |
| `mxblue-travel` | MX Blue - Full Travel | 114 | press + release, mp3 | 32K |
| `mxbrown-travel` | MX Brown - Full Travel | 114 | press + release, mp3 | 56K |
| `mxblack-travel` | MX Black - Full Travel | 114 | press + release, mp3 | 52K |
| `cream-travel` | Full Creamy Goodness | 114 | press + release, mp3 | 52K |
| `turquoise` | Turquoise (Full Travel) | 114 | press + release, mp3 | 52K |
| `eg-crystal-purple` | EG Crystal Purple | 118 | single sprite, ogg | 332K |
| `eg-oreo` | EG Oreo | 118 | single sprite, ogg | 328K |

Key counts are the number of entries in each pack's `defines` map, which includes
press and release entries on the split packs.

**Known broken:** `nk-cream` and `nk-cream-dry` ship a `config.json` that points at
`sound.ogg` while only the per-key wavs are in the folder, so Clacky refuses to load
them as-is. The 34 clips are there; they need re-splicing into one sprite with fresh
offsets. Patch welcome, or run `tools/build_pack.py` against a complete v2 pack.

## Format

A v1 pack is a folder with two things:

- `config.json` with `id`, `name`, `sound` (audio file), and `defines`, a map of
  iohook scancode to `[start_ms, duration_ms]` inside that audio file.
- the audio the `sound` field names, usually one concatenated sprite but some packs
  keep press and release clips in subfolders.

`docs/mechvibes-format.md` has both schemas (v1 sprite and v2 per-key timing) and the
W3C key-name to iohook scancode table. `docs/klack-preview-cdn.md` documents where
Klack's public preview samples live.

## Tools

```bash
# audit a pack for silent slices, late onsets, shared clips, low level
python3 tools/audit_pack.py <unzipped-pack-dir>

# convert a Mechvibes v2 pack to a trimmed, normalised v1 pack
python3 tools/build_pack.py <src-pack-dir> <out-dir> <pack-id> "<Display Name>"

# build a pack from Klack's published preview samples
python3 tools/build_klack_preview_pack.py <samples-dir> <out-dir> <pack-id> "<Display Name>"
```

Requires `ffmpeg`. The builders trim each slice to the press transient, normalise to a
common peak, fade the tail 6 ms, and regenerate offsets from the new audio, which is
the part that most community packs get wrong.

## Provenance and licensing

Code in `tools/` and `docs/`: MIT, see `LICENSE`.

Audio: these are recordings of physical switches, collected from public community
sources and, for `milky-yellow`, from Klack's publicly served preview WAVs.
`holy-pandas` comes from [tplai/kbsim](https://github.com/tplai/kbsim) under its own
MIT license, retained in `packs/holy-pandas/LICENSE`. The rest have no explicit
license attached in the copies I collected, so treat the audio as personal-use
material and credit the original recorders if you redistribute it. Details per pack in
`PROVENANCE.md`.

If you recorded one of these and want it removed or credited differently, open an
issue and it goes.
