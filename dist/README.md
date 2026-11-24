# Halo Code

Fira Code with MonoLisa-compatible OpenType feature tags, script italics, and the full Nerd Fonts
symbol set for terminals. 6 weights (Light, Regular, Retina, Medium, SemiBold, Bold) + italics.
SIL OFL 1.1 — see OFL.txt (Nerd Fonts symbols: MIT project, icons under their own licenses).

- `ttf/` — install these (double-click → Install, or copy to ~/Library/Fonts)
- `woff2/` — for the web
- `figma/` — drag an SVG onto a Figma canvas; every glyph becomes a vector layer
  (`*-glyphs`, `*-ligatures`, `*-alternates`, `HaloCode-terminal-symbols`)
- `specimen.html` — every feature shown off → on (serve the folder locally to view)

## Features (same tags as MonoLisa)

| Tag | What it does | Tag | What it does |
|---|---|---|---|
| `calt` | Contextual alternatives (case-aware `- + * :`, `____` runs) | | |
| `liga` | Whitespace ligatures (`____`) | `ss03` | Alt g 1 |
| `dlig` | Base coding ligatures `:: ... \|\| ?? ?. ;; !! ++ ** www /* */` | `ss04` | Alt g 2 |
| `cv01` | Markdown headings `## ###` | `ss05` | Alt @ |
| `cv02` | `</ /> </>` | `ss06` | Traditional @ |
| `cv03` | `<\| \|> <\|>` | `ss07` | Traditional * |
| `cv04` | Hyphen arrows `<- -> <-> <-- --> \|->` | `ss08` | Alt $ |
| `cv05` | `<= >= <>` | `ss09` | Alt & |
| `cv06` | Alt ≥ ≤ ligatures 1 | `ss10` | Alt () |
| `cv07` | Alt ≥ ≤ ligatures 2 | `ss11` | Alt {} |
| `cv08` | Other arrows `*> $> +> <*> <$>` | | |
| `cv09` | Everything built from `=`: `== === != !== := => ==> <==` | `ss13` | Hexadecimal x `0xFF` → `0×FF` |
| `cv10` | `.= ..=` | `ss14` | Crossed seven |
| `cv11` | Tilde combinations `~~ ~> ~- <~` | `ss15` | Plain zero |
| `cv12` | Ampersand combinations `&& &&&` | `ss16` | Italics without script (plain oblique) |
| `zero` | Alternate zero | `ss02` | Alt i r |
| `frac` | Fractions `1/2` (prose only: breaks `/` ligatures) | `ss12` | Thin backslash `\\n` |
| `onum` | Old-style numbers (prose only) | | |

Like MonoLisa, the coding ligatures live in `dlig` (off unless you ask for it) and the `cv01`–`cv12`
groups are opt-in extras. Each ligature belongs to exactly one tag. Fira Code draws every `=` run
(`==`, `=>`, `<==`…) with one rule and every `-` run with another, so `=>` toggles with `cv09` and
`->` with `cv04`. Fira Code's own extra alternates are kept as `cv13`–`cv38`
(single-storey a, i/l/0/3/*/~/%/| variants, broken bar `cv27`, `Fl Tl fi fj` `cv31`, `=~`, spaced `==`, `>>=`, `=<`, `/=`, `.-`, `:-`, `[]`, `{. .}`).

## VS Code
```json
"editor.fontFamily": "'Halo Code', monospace",
"editor.fontLigatures": "'calt', 'liga', 'dlig', 'cv01', 'cv02', 'cv03', 'cv04', 'cv05', 'cv08', 'cv09', 'cv11', 'cv12'",
"terminal.integrated.fontFamily": "'Halo Code'",
"editor.tokenColorCustomizations": {
  "textMateRules": [{ "scope": ["comment", "keyword", "storage.type", "storage.modifier"], "settings": { "fontStyle": "italic" } }]
}
```

## Terminals
Nerd Font icons and Powerline glyphs are built in — no patched font or fallback needed.

**Halo Code Term** (`HaloCodeTerm-*.ttf`) is the same font with `dlig cv01 cv02 cv03 cv04 cv05
cv08 cv09 cv11 cv12` folded into `calt`, so ligatures show anywhere that just "enables ligatures":
iTerm2 (Profiles → Text → Use ligatures), Terminal.app, Warp, JetBrains IDEs, Xcode, Zed.
Pick it as the family name; every feature tag is still there, and turning off `calt` turns them off.
Use plain **Halo Code** in editors where you choose features yourself (VS Code, Ghostty, kitty, WezTerm).

- **Ghostty** (`~/.config/ghostty/config`)
  ```
  font-family = Halo Code
  font-feature = dlig
  font-feature = cv01
  font-feature = cv02
  font-feature = cv03
  font-feature = cv04
  font-feature = cv05
  font-feature = cv08
  font-feature = cv09
  font-feature = cv11
  font-feature = cv12
  ```
- **WezTerm**: `config.font = wezterm.font("Halo Code")` +
  `config.harfbuzz_features = { "calt", "liga", "dlig", "cv01", "cv02", "cv03", "cv04", "cv05", "cv08", "cv09", "cv11", "cv12" }`
- **kitty**: `font_family Halo Code` + `font_features HaloCode-Regular +dlig +cv01 +cv02 +cv03 +cv04 +cv05 +cv08 +cv09 +cv11 +cv12` (repeat per style)
- **iTerm2 / Terminal.app / Warp**: use `Halo Code Term` — these apps can't select OpenType features.

## zsh prompt

`extras/zsh/duminda-halo.zsh-theme` (in the repo, next to `build.py`) is an oh-my-zsh theme drawn
with Halo Code's icons: rounded pills, git status counts (staged, modified, untracked, conflicts,
stashes, ahead/behind), a red pill during rebase/merge/cherry-pick/revert/bisect, command timer,
Node version, clock, and a transient prompt (past commands collapse to `❯`).
```
cp extras/zsh/duminda-halo.zsh-theme ~/.oh-my-zsh/custom/themes/
# then in ~/.zshrc: ZSH_THEME="duminda-halo"
```
Long branch names are shortened in the middle; set `H_BRANCH_MAX=40` in `~/.zshrc` (before oh-my-zsh
loads) to change the 30-character limit.

### `clear` that also wipes scrollback
macOS's `clear` only erases the screen, so in VS Code you can still scroll up to old output (⌘K is
VS Code's own command and empties everything). Add this to `~/.zshrc` to make `clear` do the same:
```bash
alias clear='printf "\e[H\e[2J\e[3J"'   # cursor home, erase screen, erase scrollback
```

## Rebuild
```
python3 -m venv .venv && .venv/bin/pip install fonttools brotli
.venv/bin/python -I build.py && .venv/bin/python -I specimen.py
```
