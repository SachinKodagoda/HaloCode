# Halo Code

Fira Code with MonoLisa-style OpenType feature tags, script italics for comments and keywords, and
the full Nerd Fonts symbol set built in. Six weights (Light, Regular, Retina, Medium, SemiBold, Bold)
plus italics, free under the SIL Open Font License 1.1.

**[Website and playground](https://sachinkodagoda.github.io/HaloCode/)** ·
**[Download the latest release](https://github.com/SachinKodagoda/HaloCode/releases/latest/download/HaloCode.zip)**

## Install

- **macOS (Homebrew):**
  ```
  brew tap sachinkodagoda/tap
  brew trust sachinkodagoda/tap   # Homebrew asks you to trust third-party taps once
  brew install --cask font-halo-code
  ```
- **Manually:** download `HaloCode.zip`, open `ttf/`, select all files and double-click → Install.

Two families come in the zip:

| Family | Use it in |
|---|---|
| **Halo Code** | Editors that let you pick features: VS Code, Ghostty, kitty, WezTerm |
| **Halo Code Term** | Apps with a single ligatures switch: iTerm2, Terminal.app, Warp, JetBrains, Xcode, Zed |

## VS Code

```json
"editor.fontFamily": "'Halo Code', monospace",
"editor.fontLigatures": "'calt', 'liga', 'dlig', 'cv01', 'cv02', 'cv03', 'cv04', 'cv05', 'cv08', 'cv09', 'cv11', 'cv12'",
"terminal.integrated.fontFamily": "'Halo Code Term'",
"terminal.integrated.fontLigatures.enabled": true
```

The full feature list, terminal setup and the zsh prompt theme are in [dist/README.md](dist/README.md).

## Repository

| Path | What it is |
|---|---|
| `build.py` | Builds every font from the upstream sources |
| `specimen.py` | Writes the specimen page and the Figma SVG sheets |
| `dist/` | Built fonts (`ttf/`, `woff2/`), Figma sheets, website |
| `extras/zsh/` | `duminda-halo` oh-my-zsh prompt theme |

`src/` (the upstream fonts, ~170 MB) is not in the repo. To rebuild, download Fira Code 6.2,
Victor Mono, Monaspace and Nerd Fonts Symbols Only into `src/`, then:

```
python3 -m venv .venv && .venv/bin/pip install fonttools brotli
.venv/bin/python -I build.py && .venv/bin/python -I specimen.py
```

## Licence

SIL Open Font License 1.1 — see [LICENSE](LICENSE). Halo Code is a Modified Version of Fira Code and
Victor Mono, with capitals from Monaspace Radon; Nerd Fonts symbols are under their own licences
([dist/LICENSE-NerdFonts.txt](dist/LICENSE-NerdFonts.txt)).
