# quarto-themes

A collection of [Quarto](https://quarto.org) themes, distributed as Quarto extensions.

## Presentation themes (Reveal.js)

| Theme   | Format            | Description                                         |
|---------|-------------------|-----------------------------------------------------|
| `waveparticle` | `waveparticle-revealjs`  | Minimal theme with IBM Plex Sans, JetBrains Mono, a blue accent and light/dark modes |

| Light | Dark |
|---|---|
| ![Title slide, light](assets/gallery/title-light.png) | ![Title slide, dark](assets/gallery/title-dark.png) |
| ![Colour roles, light](assets/gallery/colours-light.png) | ![Colour roles, dark](assets/gallery/colours-dark.png) |
| ![Themed figure, light](assets/gallery/figure-light.png) | ![Themed figure, dark](assets/gallery/figure-dark.png) |

### Install

Start a new deck from the starter template (copies `template.qmd` and the extension):

```bash
quarto use template ShravanTata/quarto-themes
```

Or add the theme to an existing project:

```bash
quarto add ShravanTata/quarto-themes
```

Then set the format in your slides:

```yaml
---
title: "My talk"
format: waveparticle-revealjs
---
```

Any normal [Reveal.js options](https://quarto.org/docs/presentations/revealjs/) can be layered on top:

```yaml
format:
  waveparticle-revealjs:
    footer: "My lab · 2026"
    slide-number: false
```

### Light / dark mode (`waveparticle`)

Every deck can switch between light and dark at runtime: press **D**, or click the
small button in the bottom-left corner. The choice is remembered per deck and synced
to the speaker view. Set the starting mode and button visibility in the YAML:

```yaml
format:
  waveparticle-revealjs:
    theme-mode: dark      # light (default) | dark | auto (follow OS setting)
    theme-toggle: false   # hide the on-screen button (the D key still works)
```

Changing `theme-mode` in the YAML always overrides a previously remembered choice.

For figures that don't suit both backgrounds:

| Class          | Use                                                     |
|----------------|---------------------------------------------------------|
| `.invert-dark` | `![](plot.png){.invert-dark}` – invert colours in dark mode |
| `.light-only`  | show only in light mode                                 |
| `.dark-only`   | show only in dark mode                                  |

### Slide menu and presentation tools (`waveparticle`)

Quarto's ☰ menu sits bottom-left of the mode-line. **Tools** has Fullscreen (`f`),
Speaker View (`s`), Slide Overview (`o`), PDF Export Mode (`e`), Scroll View (`r`),
Keyboard Help (`?`) and **Light / Dark Mode** (`d`). The small ☾/☀ button beside the
menu also toggles the mode. Set `menu: false` to hide the menu.

### Built-in reveal.js themes as palettes (`waveparticle`)

reveal.js's built-in themes are complete themes, so `theme: dracula` does nothing
visible under `waveparticle-revealjs` (waveparticle's colours override it). Use their
**colours** instead, one for each mode; fonts, layout and all features stay
waveparticle's:

```yaml
format:
  waveparticle-revealjs:
    palette-light: solarized   # beige | default | serif | simple | sky | solarized
    palette-dark: moon         # blood | dark | dracula | league | moon | night
```

Background, text, heading and link colours come from Quarto's theme files. Dracula and
Solarized/Moon also bring their own orange and red for `popout` and `critical`. The
other themes keep waveparticle's. Faded, subtle and border colours are mixed from each
theme's text and background.

Some originals fall below the 4.5:1 contrast guideline: Solarized's body text (4.1) and
link blue (3.4), Moon's orange and red (≈3.3), Blood's link red (2.3), and Beige's link
colour (4.0). Prefer the default palettes for talks on weak projectors. The matplotlib
helper only knows the default palettes.

### Mode-line, section numbers and navigation (`waveparticle`)

The footer is an Emacs-style status line:

```
■ Talk title ┊ §2 Section            ◀ Intro ┊ ↩ Contents ┊ Results ▶   12/40
```

Slides carry `§2.3`-style labels above their titles, and section slides show `§2`.

```yaml
format:
  waveparticle-revealjs:
    short-title: "Zebrafish review"  # mode-line label (default: footer text, then title)
    mode-line: true                  # false = plain Quarto footer
    section-numbers: true            # false = no § labels
    section-nav: true                # add ◀ prev ┊ ↩ Contents ┊ next ▶ links (default false)
    toc: true                        # adds the Contents slide the nav links to
    toc-depth: 1
```

Sections are `# Title` slides and any `## Title {.section-slide}`. The mode-line is
hidden on the title and closing slides.

**Contents slide** (`toc: true`): sections are listed as `01 Introduction`,
`02 Biomechanics`, … with numerals matching the section slides. Each section's
one-line description (the text under its heading) is shown faded beneath it. Entries are
clickable, `{.section-slide}` sections are included, and more than eight sections flow into
two columns. With `section-numbers: false` the numbers are dropped.

**PDF export** (open the deck with `?print-pdf` and print): each page gets a static
footer, `■ Talk title ┊ §2 Section` on the left and `n / N` on the right. The
section links are left out because they can't work on paper.

### Text size (`waveparticle`)

The default body size is 36px. For dense decks (reviews, many tables) set a smaller
base; headings, tables and code all scale with it:

```yaml
format:
  waveparticle-revealjs:
    base-font-size: 28
```

### Slide backgrounds in dark mode (`waveparticle`)

A colour set on a slide, such as `# Section {background-color="#e3eefb"}`, is shown as is in
light mode and as a dark tint of the same hue in dark mode, with text switched to the
dark palette.

### Works offline (`waveparticle`)

Decks never fetch anything from the network:

- **Fonts** (IBM Plex Sans, IBM Plex Math, JetBrains Mono) are bundled in
  `_extensions/waveparticle/fonts/` and copied next to each rendered deck. All are under the
  SIL Open Font License; the licences ship alongside.
- **Maths** is converted to MathML at render time (`html-math-method: mathml`), so there's
  no MathJax download. It's set in IBM Plex Math to match the text.
- The **logo** is embedded in the HTML.

### Matplotlib style (`waveparticle`)

`_extensions/waveparticle/matplotlib/` has light and dark `.mplstyle` files plus a helper that
registers the bundled fonts. After Nicolas Rougier: left/bottom spines only, faded
ticks, no frames, the slide typeface, and a colour cycle drawn from the theme roles.

```python
import sys
sys.path.insert(0, "_extensions/waveparticle/matplotlib")   # from the project root
import waveparticle_mpl

waveparticle_mpl.use("light")                # or "dark"
c = waveparticle_mpl.colors("light")         # c.salient, c.popout, c.critical, c.faded, ...

def plot(mode):
    c = waveparticle_mpl.colors(mode)
    fig, ax = plt.subplots()          # 8 x 4.5 in, saved at 200 dpi = one slide
    ax.plot(x, y, color=c.salient)
    return fig

waveparticle_mpl.save_themed(plot, "figures/speed.png", pass_mode=True)
```

The categorical colour cycle is colour-blind safe and comes from the Okabe–Ito hues, with
the theme's salient blue and popout vermillion first: blue, vermillion, bluish green,
violet, reddish purple, ochre. It has its own lightness steps for each mode, in the
same order. It was validated with protan/deutan/tritan simulation:

- adjacent series ΔE ≥ 9.6 in light and ≥ 10.1 in dark (target 8);
- the first three are mutually distinct;
- every pair differs for normal vision;
- every colour has ≥ 3:1 contrast with the background.

Beyond three series in a scatter plot, add direct labels. `waveparticle_mpl.colors(mode).cycle`
returns the list, and PowerPoint chart colours use the same hues.

`save_themed` writes `speed-light.png` and `speed-dark.png`. In a slide,
`![](figures/speed.png){.themed}` shows whichever matches the current mode, and swaps
with **D**. See `examples/waveparticle/make_figures.py` for a full example.

### PowerPoint (`waveparticle-pptx`)

The same deck can be exported to PowerPoint with the theme's colours, fonts and layouts:

```bash
quarto render talk.qmd --to waveparticle-pptx
```

or list both formats in the YAML:

```yaml
format:
  waveparticle-revealjs: default
  waveparticle-pptx:
    # reference-doc: _extensions/waveparticle/waveparticle-compact.pptx  # dense decks
```

| Reference document | Use |
|---|---|
| `waveparticle.pptx` (default) | light, text sizes matching the Reveal theme |
| `waveparticle-dark.pptx` | dark; also set `theme-mode: dark` so `{.themed}` figures pick the dark version |
| `waveparticle-compact.pptx`, `waveparticle-compact-dark.pptx` | smaller text, matching `base-font-size: 28`, for reviews and table-heavy decks |

What carries over:
- IBM Plex Sans, JetBrains Mono for code, and the palette as PowerPoint theme colours. Charts made in PowerPoint use the matplotlib colour cycle.
- Left-aligned titles with a hairline rule, the section slides (with the text under a `#` heading as a subtitle), the logo on the title slide, the mode-line hairline and slide numbers, and the table style.
- `.salient`, `.popout`, `.critical`, `.faded`, `.highlight` and `.subtle` as coloured text, plus `.light-only`/`.dark-only`, `{.themed}` figures, `{.section-slide}` and hidden slides.
- Text that follows a figure or table becomes its caption, instead of a separate untitled slide.
- In a column, text is placed above figures and tables, because Pandoc would otherwise draw a figure on top of the text that follows it.
- Callouts become a coloured "Title:" lead-in at body size; untitled `simple` callouts become plain text.
- Every slide uses the template's sizes. "Shrink text on overflow" is off, because it made sizes differ from slide to slide. Use the compact template for dense decks.

Limits (Pandoc's PowerPoint writer):
- Slides are never split, so very long tables or reference lists run off the slide.
- Code uses the body text size.
- There's no mode-line text or section numbering.

Fonts: PowerPoint needs IBM Plex Sans and JetBrains Mono on the presenting machine. Microsoft 365
usually fetches Plex on demand; otherwise install the TTFs from
`_extensions/waveparticle/matplotlib/fonts/`. To change the template's look, edit and
re-run `tools/build_pptx_reference.py` (needs `pip install python-pptx`).

### Animations (`waveparticle`)

```yaml
format:
  waveparticle-revealjs:
    animations: false   # auto (default) | true | false
```

`auto` follows the viewer's "reduce motion" system setting. `false` turns off slide
transitions, fragment fades and colour cross-fades: fragments simply appear.

### Code colours (`waveparticle`)

Code follows the Emacs setup: **Leuven** in light mode and **Catppuccin Mocha** in dark mode,
switching with **D**. Five Leuven tokens (comments, preprocessor, builtins, constants,
warnings) are deepened in the same hue to reach 4.5:1 on the code background. PowerPoint
exports use `leuven.theme`; with the dark reference document set
`highlight-style: _extensions/waveparticle/catppuccin-mocha.theme`.

### Logo (`waveparticle`)

The cat logo sits on the right of the title slide and above the title of any
`## Thank you {.closing}` slide. It's embedded in the HTML, so it works with any
output directory.

```yaml
format:
  waveparticle-revealjs:
    title-logo: cat              # default: the bundled logo
    # title-logo: img/lab.svg    # your own image, relative to the document
    # title-logo: false          # no logo
```

### Colour roles (`waveparticle`)

Colour carries meaning, after Nicolas Rougier's nano faces:

| Class        | Role                                              |
|--------------|---------------------------------------------------|
| `.salient`   | what matters: key terms, results (also links, bullets) |
| `.popout`    | the one thing to remember                         |
| `.critical`  | warnings, caveats, limitations                    |
| `.faded`     | asides, citations, secondary detail               |
| `.subtle`    | background tint                                   |
| `**strong**` | weight only, no colour                            |

The palettes live at the top of `_extensions/waveparticle/waveparticle.scss` (`$wp-light`,
`$wp-dark`). Every text colour has at least 4.5:1 contrast with its background
(WCAG AA), so it stays legible on washed-out projectors. `.accent`, `.accent-2` and
`.muted` are kept as aliases.

### Signature touches (`waveparticle`)

- **Title wave**: a small wave above the deck title, after the waves in the logo. It's on the PowerPoint title slide too. `title-motif: bar` gives the straight accent bar instead.
- **Section numerals**: section slides show a large translucent `02` to the right of the title, like a chapter opener. Content slides keep their `§2.3` labels. `section-numbers: false` turns both off.
- **Cat in the mode-line**: the logo rides along the top edge of the mode-line and moves from left to right as the talk progresses, after Emacs's nyan-mode. It replaces reveal.js's progress bar. Turn it off with `mode-line-cat: false`.
- **Closing quote**: a blockquote on a `{.closing}` slide becomes a soft, centred quote box; a second paragraph (`— Author`) is the faded attribution.

```markdown
## Thank you {.closing}

Questions?

> Human nature is like water. It takes the shape of its container.
>
> — Wallace Stevens
```

### Quiet details (`waveparticle`)

- **Callouts**: no fill and no icon. A thin left rule and a small title in the role colour (note/tip = salient, warning/caution = popout, important = critical), with the body a touch below body size.
- **Figure captions**: small, faded and left-aligned.
- **Citations**: a step smaller than the surrounding text (0.82em), in their normal colours.
- **Dark mode**: paper figures with white backgrounds are dimmed slightly and get rounded corners. `{.themed}`, `.invert-dark` and the logo are left alone.
- **Numbers**: IBM Plex's digits are equal width, so columns of numbers line up.
- **Small notes**: `::: {.smaller}` blocks (sources, credits) are small and faded. Quarto's own `.smaller` only works on whole slides.
- **Stretched figures**: lone images that Reveal stretches to fill the slide are shrunk to end above the mode-line.
- **Videos**: no black letterbox bars.
- **Line breaks**: multi-line titles are balanced, and paragraphs avoid one-word last lines.
- **Narrow columns**: text in columns is hyphenated to soften the ragged edge. Code never is.
- **Title slide**: authors in a row, each with a small faded affiliation; the date in faded mono.
- **Code blocks**: a faded language label (`python`, `bash`, …) in the corner, like org-mode's `#+begin_src`. It gives way to the copy button on hover.
- **Table headers**: smaller, faded, slightly spaced labels above the rule, so the data rows lead (PowerPoint too).

### Other classes (`waveparticle`)

| Class         | Use                                          |
|---------------|----------------------------------------------|
| `.highlight`  | `[text]{.highlight}` – marker highlight      |
| `.statement`  | `## {.statement}` – big single-idea slide    |
| `.section-slide` | `## Title {.section-slide}` – section divider (centred, large) |
| `.closing`    | `## Thank you {.closing}` – centred closing slide with the logo, no mode-line |

## Repository layout

```
_extensions/<theme>/     # one self-contained extension per theme
  _extension.yml         # format defaults
  <theme>.scss           # SCSS (scss:defaults + scss:rules); colours via CSS variables
  <theme>.lua            # filter: reads document options, injects the scripts
  waveparticle-mode.js          # runtime light/dark switching
  waveparticle-deck.js          # mode-line, section numbers, section navigation
  waveparticle-logo.png         # title/closing logo (embedded at render time)
  fonts/                 # bundled web fonts (woff2) + licences
  matplotlib/            # waveparticle.mplstyle, waveparticle-dark.mplstyle, waveparticle_mpl.py, TTF fonts
  waveparticle*.pptx     # PowerPoint reference documents (light/dark, default/compact)
examples/<theme>/        # demo deck exercising every element (+ make_figures.py)
template.qmd             # starter deck for `quarto use template`
index.qmd                # gallery page published to GitHub Pages
assets/gallery/          # screenshots used by the README and gallery
tools/screenshots.mjs    # regenerates assets/gallery (Node 22+, Chrome)
tools/build_pptx_reference.py  # regenerates the PowerPoint reference documents
.github/workflows/       # renders and publishes the gallery on push to main
.quartoignore            # keeps repo-only files out of `quarto use template`
_quarto.yml              # renders index.qmd and all examples into _output/
```

## Development

```bash
quarto render                              # build the gallery and example decks into _output/
quarto preview examples/waveparticle/template.qmd # live-reload while editing SCSS
python examples/waveparticle/make_figures.py      # rebuild the demo's light/dark figures
node tools/screenshots.mjs                 # refresh assets/gallery after visual changes
```

The gallery is published by `.github/workflows/publish.yml` on every push to `main`.
One-time setup on GitHub: Settings → Pages → Source: **GitHub Actions**.

To add a new theme, copy `_extensions/waveparticle/` to `_extensions/<name>/`, rename the SCSS file,
update `_extension.yml`, and add a demo in `examples/<name>/`.
