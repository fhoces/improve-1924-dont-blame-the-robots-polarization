"""Plot our three smoothed curves. Usage: python3 -I code/plot_figE.py <out folder>"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
o = sys.argv[1]
C = pd.read_csv(os.path.join(o, "figE_curves.tsv"), sep="\t")
fig, ax = plt.subplots(figsize=(7, 5))
for k, c in [("1979-89", "#c8615e"), ("1989-2000", "black"), ("2000-07", "#1fb4e6")]:
    ax.plot(C.percentile, C[k + " smoothed"], color=c, lw=2.5, label=k)
ax.axhline(0, color="#bbb", lw=0.8); ax.set_ylim(-0.2, 0.3); ax.set_xlim(0, 100)
ax.set_xlabel("Occupational wage percentile (ranked by 1979 occupational mean log wage)")
ax.set_ylabel("Change in log employment share"); ax.legend(frameon=False)
ax.set_title("Figure E rebuilt from public CPS-ORG files (our code)")
fig.tight_layout(); fig.savefig(os.path.join(o, "figE_ours.png"), dpi=110)
