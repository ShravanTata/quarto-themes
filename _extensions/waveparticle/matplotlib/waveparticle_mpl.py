"""Matplotlib styling that matches the `waveparticle` Quarto theme.

Usage, from a document in a project where the extension is installed:

    import sys
    sys.path.insert(0, "_extensions/waveparticle/matplotlib")   # path from the project root
    import waveparticle_mpl

    waveparticle_mpl.use("light")          # or "dark": style + bundled fonts
    c = waveparticle_mpl.colors("light")   # semantic roles: c.salient, c.popout, ...

Figures that follow the slide's light/dark toggle:

    def plot():
        fig, ax = plt.subplots()
        ax.plot(x, y)
        return fig

    waveparticle_mpl.save_themed(plot, "figures/speed.png")
    # writes figures/speed-light.png and figures/speed-dark.png;
    # in the slide:  ![](figures/speed.png){.themed}

Everything here is local: fonts are loaded from ./fonts, nothing is downloaded.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Iterator

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.figure import Figure

HERE = Path(__file__).resolve().parent
MODES = ("light", "dark")

# Colour-blind-safe categorical cycles (see the .mplstyle files).
CYCLES = {
    "light": ["#2670c8", "#bb4c16", "#00845f", "#6b4fbf", "#b0568a", "#a26f00"],
    "dark": ["#3987e5", "#d95926", "#1a9e75", "#7d7ae8", "#cf6c96", "#b58800"],
}

PALETTES = {
    "light": dict(
        bg="#fcfcfb", ink="#2b2b2b", salient="#2670c8", popout="#bb4c16",
        critical="#c92a2a", faded="#6b7280", subtle="#f1f1ef", border="#e6e5e0",
    ),
    "dark": dict(
        bg="#11111b", ink="#cdd6f4", salient="#89b4fa", popout="#fab387",
        critical="#f38ba8", faded="#9399b2", subtle="#1e1e2e", border="#313244",
    ),
}

_fonts_registered = False


def _check_mode(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    return mode


def register_fonts() -> None:
    """Make the bundled IBM Plex Sans and JetBrains Mono available to matplotlib."""
    global _fonts_registered
    if _fonts_registered:
        return
    for path in sorted((HERE / "fonts").glob("*.ttf")):
        font_manager.fontManager.addfont(str(path))
    _fonts_registered = True


def style_path(mode: str = "light") -> Path:
    """Path to the .mplstyle file for `mode`."""
    name = "waveparticle.mplstyle" if _check_mode(mode) == "light" else "waveparticle-dark.mplstyle"
    return HERE / name


def use(mode: str = "light") -> None:
    """Apply the theme style globally (fonts included)."""
    register_fonts()
    plt.style.use(style_path(mode))


@contextmanager
def style(mode: str = "light") -> Iterator[None]:
    """Apply the theme style only inside a `with` block."""
    register_fonts()
    with plt.style.context(style_path(mode)):
        yield


def colors(mode: str = "light") -> SimpleNamespace:
    """Semantic colours (bg, ink, salient, popout, critical, faded, subtle,
    border) plus `cycle`, the colour-blind-safe categorical colours in order."""
    mode = _check_mode(mode)
    return SimpleNamespace(**PALETTES[mode], cycle=list(CYCLES[mode]))


def save_themed(
    plot: Callable[..., Figure],
    path: str | Path,
    pass_mode: bool = False,
    **savefig_kwargs,
) -> tuple[Path, Path]:
    """Render `plot()` once per mode and save `<stem>-light<ext>` and `<stem>-dark<ext>`.

    `plot` must create and return a Figure. With `pass_mode=True` it is called
    as `plot(mode)`, so it can pick semantic colours via `colors(mode)`.
    Reference the pair in a slide with `![](<path>){.themed}`.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    written = []
    for mode in MODES:
        with style(mode):
            fig = plot(mode) if pass_mode else plot()
            out = path.with_name(f"{path.stem}-{mode}{path.suffix}")
            fig.savefig(out, **savefig_kwargs)
            plt.close(fig)
            written.append(out)
    return written[0], written[1]
