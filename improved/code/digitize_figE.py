"""Read the three curves of the authors' Figure E (the EPI chart image) at chosen percentiles.
Usage: python3 -I code/digitize_figE.py <figE png> <out tsv>
Calibration from the image itself: y tick marks (0.3 at row 242 ... -0.2 at row 807),
x label centres (0 at column 179.0, 100 at column 1122.5)."""
import sys
import numpy as np
from PIL import Image

YT = [(0.3, 242.0), (0.25, 298.5), (0.2, 355.0), (0.15, 412.0), (0.1, 468.5), (0.05, 524.5),
      (0.0, 581.0), (-0.05, 638.0), (-0.1, 694.5), (-0.15, 751.0), (-0.2, 807.0)]
X0, X100 = 179.0, 1122.5
LABELS = [(885, 990, 425, 452), (1000, 1130, 484, 512), (1022, 1130, 598, 626)]  # text boxes

def classes(p):
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    pink = (r > 170) & (g < 150) & (b < 150) & (r - g > 60)
    black = (r < 60) & (g < 60) & (b < 60)
    cyan = (b > 200) & (r < 120) & (g > 150)
    return {"1979-89": pink, "1989-2000": black, "2000-07": cyan}

def main(png, out):
    im = np.array(Image.open(png).convert("RGB")).astype(int)
    a, b = np.polyfit([r for _, r in YT], [v for v, _ in YT], 1)
    masks = classes(im)
    pts = {"1979-89": [10, 25, 40, 45, 60, 80, 90, 99],
           "1989-2000": [10, 20, 25, 30, 40, 45, 80, 90, 99],
           "2000-07": [2, 15, 20, 25, 30, 40, 50]}
    rows = []
    for curve, pcts in pts.items():
        m = masks[curve]
        for pc in pcts:
            c = int(round(X0 + (X100 - X0) * pc / 100))
            ys = [r for r in range(235, 812) if m[r, c - 1:c + 2].any()
                  and not any(x1 <= c <= x2 and y1 <= r <= y2 for x1, x2, y1, y2 in LABELS)]
            if not ys:
                rows.append((curve, pc, c, "", "", "no pixels")); continue
            runs, s = [], ys[0]
            for i in range(1, len(ys) + 1):
                if i == len(ys) or ys[i] != ys[i - 1] + 1:
                    runs.append((s, ys[i - 1])); s = ys[i] if i < len(ys) else None
            note = "one run" if len(runs) == 1 else f"{len(runs)} runs {runs}"
            lo, hi = max(runs, key=lambda t: t[1] - t[0])
            yc = (lo + hi) / 2
            rows.append((curve, pc, c, f"{a * yc + b:.4f}", f"{hi - lo + 1}", note))
    with open(out, "w") as f:
        f.write("curve\tpercentile\tcolumn\tvalue_read\tline_px\tnote\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(open(out).read())

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
