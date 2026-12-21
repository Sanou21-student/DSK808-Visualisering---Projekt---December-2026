# check_colours.py  (Ana and Zorka)
# Optional check: do the RQ2 and RQ3 colours stay different for colour-blind people?
# Run:  python check_colours.py   (colorspacious is in requirements.txt)

import math
from colorspacious import cspace_convert
from plotly.colors import hex_to_rgb, unlabel_rgb

from shared import ORIGIN_COLORS, SELECTED_COLOR, COMPARE_COLOR

# kind of vision -> name in colorspacious. severity 100 = the full condition (-anopia)
VISION = {
    "normal vision": None,
    "red-blind (protanopia)": "protanomaly",
    "green-blind (deuteranopia)": "deuteranomaly",
    "blue-blind (tritanopia)": "tritanomaly",
}

# the first palette (ColorBrewer Set2), kept to show why it was replaced
SET2_OLD = {"EU/EFTA/UK": "#66c2a5", "Asia": "#fc8d62", "Americas": "#8da0cb", "Africa": "#e78ac3",
            "Other Europe": "#a6d854", "Ukraine": "#ffd92f", "Danish": "#b3b3b3", "Other/unknown": "#e5c494"}


def to_rgb(colour):
    """'#D55E00' or 'rgb(213, 94, 0)' -> [0.84, 0.37, 0.0] (values between 0 and 1)."""
    if colour.startswith("#"):
        values = hex_to_rgb(colour)
    else:
        values = unlabel_rgb(colour)
    return [v / 255 for v in values]


def simulate(rgb, kind):
    """How the colour looks with this kind of colour blindness."""
    if kind is None:
        return rgb
    cvd = {"name": "sRGB1+CVD", "cvd_type": kind, "severity": 100}
    seen = cspace_convert(rgb, cvd, "sRGB1")
    return [min(max(v, 0), 1) for v in seen]          # keep every value between 0 and 1


def delta_e(a, b):
    """Colour difference: the straight-line distance between two colours in CAM02-UCS."""
    a = cspace_convert(a, "sRGB1", "CAM02-UCS")
    b = cspace_convert(b, "sRGB1", "CAM02-UCS")
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def check(title, palette):
    """Print the most similar pair of colours in the palette, for every kind of vision."""
    print(title)
    names = list(palette)
    for vision, kind in VISION.items():
        colours = {}
        for name in names:
            colours[name] = simulate(to_rgb(palette[name]), kind)

        smallest = None
        closest = None
        for i in range(len(names)):
            for j in range(i + 1, len(names)):         # every pair once
                difference = delta_e(colours[names[i]], colours[names[j]])
                if smallest is None or difference < smallest:
                    smallest = difference
                    closest = names[i] + " vs " + names[j]
        print(f"  {vision:28s} closest pair: {closest}, Delta E = {smallest:.1f}")


if __name__ == "__main__":
    # RQ2 and RQ3: citizenship groups
    check("Old palette (ColorBrewer Set2)", SET2_OLD)
    check("New palette (Okabe-Ito)", ORIGIN_COLORS)

    # RQ3: selected vs comparison municipality
    check("RQ3: selected vs comparison", {"selected": SELECTED_COLOR, "comparison": COMPARE_COLOR})