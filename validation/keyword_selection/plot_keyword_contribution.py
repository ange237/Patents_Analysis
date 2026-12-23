"""Figure of the keyword check (Step 0): what each keyword and each alternative changes in the sector query.

Reads outputs/keyword_decisions.csv (written by keywords_search.ipynb) and writes
outputs/keyword_contribution.png. Run from validation/keyword_selection/:

    python plot_keyword_contribution.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
KEPT, NOT_ADDED, INK = "#C00018", "#8B98A9", "#4A5160"

table = pd.read_csv(HERE / "outputs" / "keyword_decisions.csv")
panels = [
    ("proposed", KEPT, "The ten keywords: families lost if the keyword is removed\n"
                       "(found by no CPC code and no other keyword)"),
    ("alternative", NOT_ADDED, "The 16 alternatives, tested and not added: families gained if the phrase is added\n"
                               "(found by no CPC code and none of the ten keywords; gains overlap)"),
]
sizes = [int(table.group.eq(group).sum()) for group, _, _ in panels]
fig, axes = plt.subplots(2, 1, figsize=(10, 9.5), sharex=True, gridspec_kw={"height_ratios": sizes})
for ax, (group, color, title) in zip(axes, panels):
    rows = table[table.group == group].sort_values(["decision_families", "phrase"], ascending=[True, False])
    labels = [p + (" *" if guard else "") for p, guard in zip(rows.phrase, rows.requires_vehicle_context)]
    ax.barh(labels, rows.decision_families, color=color, height=0.7)
    for y, value in enumerate(rows.decision_families):
        ax.text(value + 40, y, f"{value:,}", va="center", fontsize=9, color=INK)
    ax.set_title(title, fontsize=11, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E3E3E3", linewidth=0.8)
    ax.set_axisbelow(True)
axes[-1].set_xlabel("DOCDB families, priority 2000-2025 (TIP run of 13 December 2026)")
axes[-1].set_xlim(0, 4900)
fig.text(0.01, 0.005, "* counted only when a vehicle expression (electric vehicle, EV, PHEV, ...) "
         "is in the title or abstract of the same application", fontsize=8.5, color=INK)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(HERE / "outputs" / "keyword_contribution.png", dpi=200)
