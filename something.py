import os
import matplotlib.pyplot as plt
from PIL import Image

IMG_WEEK1 = "IMG_8256.jpg"   # Ajusta la ruta a tu captura de Semana 1 (3 fijados)
IMG_DAY18 = "IMG_8485.jpg"   # Ajusta la ruta a tu captura del 6 dic (3 fijados >=100k)
OUT_PATH = "docs/pinned_proof.png"

os.makedirs("docs", exist_ok=True)


def crop_row(im, y1_ratio, y2_ratio):
    w, h = im.size
    return im.crop((0, int(h * y1_ratio), w, int(h * y2_ratio)))


row_w1 = crop_row(Image.open(IMG_WEEK1).convert("RGB"), 0.250, 0.452)
row_now = crop_row(Image.open(IMG_DAY18).convert("RGB"), 0.453, 0.655)

fig, axes = plt.subplots(2, 1, figsize=(8.5, 6.8), dpi=240, facecolor="#FFFFFF")
fig.suptitle(
    "Production Proof: Top 3 Pinned Clips Progression",
    fontsize=14, fontweight="bold", color="#0F172A", y=0.97
)

axes[0].imshow(row_w1)
axes[0].set_title(
    "Week 1 Snapshot — ~452k views across Top 3 (277.3k · 157.9k · 16.8k)",
    fontsize=10.5, fontweight="bold", color="#334155", loc="left", pad=8
)
axes[0].set_xticks([])
axes[0].set_yticks([])
for sp in axes[0].spines.values():
    sp.set_edgecolor("#CBD5E1")
    sp.set_linewidth(1.2)

axes[1].imshow(row_now)
axes[1].set_title(
    "Day 18 Snapshot (Dec 6) — 1.68M views across Top 3 (852.6k · 631.9k · 197.7k | 3.7×)",
    fontsize=10.5, fontweight="bold", color="#EA580C", loc="left", pad=8
)
axes[1].set_xticks([])
axes[1].set_yticks([])
for sp in axes[1].spines.values():
    sp.set_edgecolor("#EA580C")
    sp.set_linewidth(1.5)

fig.text(
    0.5, 0.015,
    "Note: Dec 6 pinned total (1,682,115 views) aligns within +0.19% of the Dec 4 yt-dlp CSV snapshot (1,678,900 views).",
    ha="center", fontsize=8.5, color="#64748B", style="italic"
)

plt.tight_layout(rect=[0.02, 0.04, 0.98, 0.93])
plt.savefig(OUT_PATH, dpi=240)
plt.close()
print(f"Guardado en {OUT_PATH}")