"""Build the example figures for the demo deck (light and dark versions).

    python examples/waveparticle/make_figures.py
"""

import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_extensions" / "waveparticle" / "matplotlib"))
import waveparticle_mpl  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
rng = np.random.default_rng(7)

speed = np.sort(rng.uniform(0.5, 5.0, 60))
wild_type = 2.1 + 1.6 * speed + rng.normal(0, 0.45, speed.size)
mutant = 2.4 + 0.9 * speed + rng.normal(0, 0.45, speed.size)


def tailbeat(mode):
    """Colour carries meaning: the result is salient, the comparison is faded."""
    c = waveparticle_mpl.colors(mode)
    fig, ax = plt.subplots()
    ax.scatter(speed, mutant, s=18, color=c.faded, alpha=0.6, label="mutant")
    ax.scatter(speed, wild_type, s=18, color=c.salient, label="wild type")
    fit = np.polyfit(speed, wild_type, 1)
    xs = np.linspace(speed.min(), speed.max(), 50)
    ax.plot(xs, np.polyval(fit, xs), color=c.salient)
    ax.annotate(
        f"slope {fit[0]:.1f} Hz per BL/s",
        xy=(3.0, np.polyval(fit, 3.0)), xytext=(3.4, 3.2),
        color=c.popout, fontweight="semibold",
        arrowprops=dict(arrowstyle="-", color=c.popout, lw=1),
    )
    ax.set_xlabel("Swimming speed (BL/s)")
    ax.set_ylabel("Tail-beat frequency (Hz)")
    ax.set_title("Wild-type fish beat faster at speed")
    ax.legend(loc="upper left")
    return fig


def cycle(mode):
    """The default categorical colour cycle."""
    fig, ax = plt.subplots()
    t = np.linspace(0, 2 * np.pi, 200)
    for i in range(6):
        ax.plot(t, np.sin(t + i * 0.45) + i * 0.35, label=f"series {i + 1}")
    ax.set_xlabel("Phase (rad)")
    ax.set_ylabel(r"Curvature $\kappa$ (a.u.)")
    ax.set_title("Default colour cycle")
    ax.legend(ncols=3, loc="lower left")
    return fig


if __name__ == "__main__":
    for name, fn in [("tailbeat", tailbeat), ("cycle", cycle)]:
        for path in waveparticle_mpl.save_themed(fn, OUT / f"{name}.png", pass_mode=True):
            print("wrote", path.relative_to(ROOT))
